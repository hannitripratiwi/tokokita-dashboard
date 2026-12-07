import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_autorefresh import st_autorefresh

BIRU = "#257de0"

st.set_page_config(page_title="Dashboard TokoKita", layout="wide")

# Muat ulang halaman otomatis setiap 30 detik
st_autorefresh(interval=30_000, key="auto_refresh")


@st.cache_data(ttl=20)
def muat_data():
    conn = sqlite3.connect("toko.db")
    df = pd.read_sql("SELECT * FROM orders", conn, parse_dates=["order_date"])
    conn.close()
    return df


df = muat_data()

st.title("Dashboard penjualan TokoKita")

# ---------- Filter di sidebar ----------
st.sidebar.header("Filter")

if st.sidebar.button("Muat ulang data sekarang"):
    st.cache_data.clear()
    st.rerun()

tgl_min = df["order_date"].min().date()
tgl_maks = df["order_date"].max().date()
rentang = st.sidebar.date_input("Rentang tanggal", (tgl_min, tgl_maks),
                                min_value=tgl_min, max_value=tgl_maks)
if len(rentang) != 2:      # pengguna baru memilih tanggal awal
    st.stop()

semua_kota = sorted(df["city"].unique())
semua_kategori = sorted(df["category"].unique())
kota = st.sidebar.multiselect("Kota", semua_kota, default=semua_kota)
kategori = st.sidebar.multiselect("Kategori", semua_kategori, default=semua_kategori)

f = df[
    (df["order_date"].dt.date >= rentang[0])
    & (df["order_date"].dt.date <= rentang[1])
    & (df["city"].isin(kota))
    & (df["category"].isin(kategori))
]

if f.empty:
    st.warning("Tidak ada data untuk filter ini.")
    st.stop()

# ---------- KPI ----------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total revenue", f"Rp {f['revenue'].sum() / 1e6:,.1f} jt")
k2.metric("Total order", f"{f['order_id'].nunique():,}")
k3.metric("Customer unik", f"{f['customer_id'].nunique():,}")
k4.metric("Rata-rata order", f"Rp {f['revenue'].mean() / 1e3:,.0f} rb")

# ---------- Grafik tren ----------
f = f.assign(bulan=f["order_date"].dt.strftime("%Y-%m"))
tren = f.groupby("bulan", as_index=False)["revenue"].sum()

st.subheader("Revenue per bulan")
fig_tren = px.line(tren, x="bulan", y="revenue", markers=True,
                   color_discrete_sequence=[BIRU])
st.plotly_chart(fig_tren)

# ---------- Kategori dan kota berdampingan ----------
kiri, kanan = st.columns(2)

with kiri:
    st.subheader("Revenue per kategori")
    per_kat = f.groupby("category", as_index=False)["revenue"].sum().sort_values("revenue")
    st.plotly_chart(px.bar(per_kat, x="revenue", y="category", orientation="h",
                           color_discrete_sequence=[BIRU]))

with kanan:
    st.subheader("Revenue per kota")
    per_kota = f.groupby("city", as_index=False)["revenue"].sum().sort_values("revenue")
    st.plotly_chart(px.bar(per_kota, x="revenue", y="city", orientation="h",
                           color_discrete_sequence=[BIRU]))

# ---------- Tabel data terbaru ----------
st.subheader("10 transaksi terbaru")
st.dataframe(f.sort_values("order_id", ascending=False).head(10))
