import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import joblib
import io
import os

# 1. Pengaturan Layar Penuh & Tema Industrial
st.set_page_config(
    page_title="Sistem Monitoring Bongkar Muat",
    page_icon="🏭",
    layout="wide"
)

st.markdown("""
    <style>
    div[data-testid="metric-container"] {
        background-color: #1e293b;
        border: 1px solid #334155;
        padding: 15px;
        border-radius: 8px;
        color: white;
    }
    </style>
""", unsafe_allow_html=True)

model = joblib.load('model_keterlambatan.pkl')

def convert_df_to_excel(df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Laporan')
    return output.getvalue()

st.title("🏭 Sistem Monitoring & Prediksi Keterlambatan Bongkar Muat")
st.caption("Dashboard Operasional Pelabuhan & Logistik Kargo — Real-Time Control Room")

tab1, tab2, tab3 = st.tabs([
    "🔮 Prediksi & Riwayat Operasional", 
    "📊 Analisis Grafik & Data Excel", 
    "🚢 Simulasi Control Room"
])

# ================= TAB 1: PREDIKSI, FILTER & DOWNLOAD =================
with tab1:
    kolom_kiri, kolom_kanan = st.columns([1, 1.4], gap="large")
    
    with kolom_kiri:
        st.subheader("1. Input Data Operasional Kapal")
        with st.form("form_bongkar_muat"):
            nama_kapal = st.text_input("Nama Kapal", placeholder="Contoh: KM Nusantara 01")
            jumlah_crane = st.number_input("Jumlah Crane Aktif", min_value=1, max_value=10, value=2)
            tonase_kargo = st.number_input("Total Tonase Kargo (Ton)", min_value=100, value=5000)
            cuaca = st.selectbox("Kondisi Cuaca", ["Cerah", "Hujan"])
            jumlah_buruh = st.number_input("Jumlah Tenaga Kerja / Buruh", min_value=5, max_value=100, value=20)
            submit = st.form_submit_button("Simpan & Prediksi Keterlambatan", width="stretch")

        if submit:
            if not nama_kapal.strip():
                st.warning("Harap isi Nama Kapal terlebih dahulu.")
            else:
                cuaca_angka = 1 if cuaca == "Hujan" else 0
                hasil_prediksi = model.predict([[jumlah_crane, tonase_kargo, cuaca_angka, jumlah_buruh]])[0]
                status_teks = "BERPOTENSI TERLAMBAT" if hasil_prediksi == 1 else "TEPAT WAKTU"

                if hasil_prediksi == 1:
                    st.error(f"⚠️ Peringatan: Kapal **{nama_kapal}** diprediksi **{status_teks}**!")
                else:
                    st.success(f"✅ Aman: Kapal **{nama_kapal}** diprediksi **{status_teks}**.")

                data_baru = pd.DataFrame([{
                    "Nama Kapal": nama_kapal,
                    "Jumlah Crane": jumlah_crane,
                    "Tonase (Ton)": tonase_kargo,
                    "Cuaca": cuaca,
                    "Jumlah Buruh": jumlah_buruh,
                    "Hasil Prediksi": status_teks
                }])

                file_log = "riwayat_bongkar_muat.csv"
                if os.path.exists(file_log):
                    data_baru.to_csv(file_log, mode='a', header=False, index=False)
                else:
                    data_baru.to_csv(file_log, index=False)

    with kolom_kanan:
        st.subheader("2. Riwayat Pencatatan & Unduh Laporan")
        if os.path.exists("riwayat_bongkar_muat.csv"):
            df_riwayat = pd.read_csv("riwayat_bongkar_muat.csv")
            
            m1, m2, m3 = st.columns(3)
            m1.metric("Total Kapal", f"{len(df_riwayat)} Kapal")
            telat_count = (df_riwayat["Hasil Prediksi"] == "BERPOTENSI TERLAMBAT").sum()
            m2.metric("Potensi Terlambat", f"{telat_count} Kapal")
            m3.metric("Total Tonase", f"{df_riwayat['Tonase (Ton)'].sum():,.0f} Ton")

            f1, f2 = st.columns(2)
            filter_status = f1.multiselect("Filter Status Prediksi:", df_riwayat["Hasil Prediksi"].unique(), default=df_riwayat["Hasil Prediksi"].unique())
            filter_cuaca = f2.multiselect("Filter Cuaca:", df_riwayat["Cuaca"].unique(), default=df_riwayat["Cuaca"].unique())
            
            df_filtered = df_riwayat[
                (df_riwayat["Hasil Prediksi"].isin(filter_status)) & 
                (df_riwayat["Cuaca"].isin(filter_cuaca))
            ]

            st.dataframe(df_filtered, width="stretch", hide_index=True)

            dl1, dl2 = st.columns(2)
            dl1.download_button(
                label="📥 Unduh Laporan (.CSV)",
                data=df_filtered.to_csv(index=False).encode('utf-8'),
                file_name="laporan_bongkar_muat.csv",
                mime="text/csv",
                width="stretch"
            )
            dl2.download_button(
                label="📊 Unduh Laporan (.XLSX)",
                data=convert_df_to_excel(df_filtered),
                file_name="laporan_bongkar_muat.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch"
            )
        else:
            st.info("Belum ada data pencatatan.")

# ================= TAB 2: GRAFIK PLOTLY & DATA EXCEL =================
with tab2:
    st.subheader("Analisis Visual & Dataset Simulasi Excel")
    if os.path.exists("data_simulasi_bongkar_muat.xlsx"):
        df_excel = pd.read_excel("data_simulasi_bongkar_muat.xlsx")
        
        kolom_angka = df_excel.select_dtypes(include=['number']).columns.tolist()
        kolom_teks = df_excel.select_dtypes(include=['object']).columns.tolist()

        kpi1, kpi2, kpi3 = st.columns(3)
        kpi1.metric("Total Dataset", f"{len(df_excel)} Baris")
        if kolom_angka:
            kpi2.metric(f"Rata-rata {kolom_angka[0]}", f"{df_excel[kolom_angka[0]].mean():,.1f}")
        if len(kolom_angka) > 1:
            kpi3.metric(f"Maksimum {kolom_angka[1]}", f"{df_excel[kolom_angka[1]].max():,.1f}")

        st.divider()
        
        g_kiri, g_kanan = st.columns(2)
        with g_kiri:
            if len(kolom_angka) >= 1:
                fig_bar = px.bar(
                    df_excel.head(25), 
                    y=kolom_angka[0], 
                    color=kolom_teks[-1] if kolom_teks else None,
                    title=f"Distribusi {kolom_angka[0]} (25 Data Teratas)",
                    template="plotly_dark"
                )
                st.plotly_chart(fig_bar, width="stretch")
        with g_kanan:
            if kolom_teks:
                df_pie = df_excel[kolom_teks[-1]].value_counts().reset_index()
                df_pie.columns = ["Kategori", "Jumlah"]
                fig_pie = px.pie(
                    df_pie, 
                    names="Kategori", 
                    values="Jumlah", 
                    hole=0.45,
                    title=f"Proporsi {kolom_teks[-1]}",
                    template="plotly_dark"
                )
                st.plotly_chart(fig_pie, width="stretch")

        st.divider()
        st.markdown("**📋 Tabel Lengkap Data Excel**")
        st.dataframe(df_excel, width="stretch", hide_index=True)
        st.download_button(
            label="📥 Unduh Ulang Dataset Excel (.XLSX)",
            data=convert_df_to_excel(df_excel),
            file_name="dataset_simulasi_bongkar_muat.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.warning("File `data_simulasi_bongkar_muat.xlsx` tidak ditemukan.")

# ================= TAB 3: SIMULASI CONTROL ROOM (GAUGE CHART) =================
with tab3:
    st.subheader("Simulasi Interaktif Control Room")
    sim_kiri, sim_kanan = st.columns([1, 1.3], gap="large")
    
    with sim_kiri:
        sim_tonase = st.slider("Tonase Kargo (Ton)", 500, 20000, 5000, step=500)
        sim_crane = st.slider("Jumlah Crane Aktif", 1, 10, 2)
        sim_buruh = st.slider("Jumlah Tenaga Kerja / Buruh", 5, 100, 20, step=5)
        sim_cuaca = st.selectbox("Kondisi Cuaca Pelabuhan", [
            "Cerah (Normal)", 
            "Berawan / Angin Kencang (-20% Efisiensi)", 
            "Hujan Lebat / Badai (-40% Efisiensi)"
        ])

    with sim_kanan:
        faktor_cuaca = 1.25 if "Berawan" in sim_cuaca else (1.6 if "Hujan" in sim_cuaca else 1.0)
        kapasitas_per_jam = (sim_crane * 120) + (sim_buruh * 5)
        estimasi_jam = (sim_tonase / kapasitas_per_jam) * faktor_cuaca
        batas_normal = 24.0

        sk1, sk2 = st.columns(2)
        sk1.metric("Kapasitas Bongkar", f"{kapasitas_per_jam:,.0f} Ton/Jam")
        sk2.metric("Estimasi Durasi", f"{estimasi_jam:.1f} Jam", delta=f"{estimasi_jam - batas_normal:.1f} Jam dari batas 24j", delta_color="inverse")

                # Gauge Chart (Indikator Jarum Pabrik)
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=estimasi_jam,
            domain={'x': list((0, 1)), 'y': list((0, 1))},
            title={'text': "Indikator Durasi Bongkar Muat (Batas Normal: 24 Jam)"},
            delta={'reference': batas_normal, 'increasing': {'color': "#ef4444"}, 'decreasing': {'color': "#10b981"}},
            gauge={
                'axis': {'range': list((0, 48))},
                'bar': {'color': "#ef4444" if estimasi_jam > batas_normal else "#10b981"},
                'steps': [
                    {'range': list((0, 18)), 'color': "rgba(16, 185, 129, 0.2)"},
                    {'range': list((18, 24)), 'color': "rgba(245, 158, 11, 0.2)"},
                    {'range': list((24, 48)), 'color': "rgba(239, 68, 68, 0.2)"}
                ],
                'threshold': {'line': {'color': "white", 'width': 4}, 'thickness': 0.75, 'value': batas_normal}
            }
        ))
        fig_gauge.update_layout(height=300, margin=dict(t=50, b=10, l=20, r=20), template="plotly_dark")
        st.plotly_chart(fig_gauge, width="stretch")
#Gauge Chart (Indikator Jarum Pabrik)
        