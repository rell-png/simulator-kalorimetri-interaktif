import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

c_ice, c_water, c_steam, c_aq = 2.09, 4.184, 2.01, 3.93
L_fusion, L_vapor = 334.0, 2260.0

SALTS = {
    "NaCl — Garam Dapur (+3.9 kJ/mol, Netral)": (58.44, 3.9),
    "NaOH — Natrium Hidroksida (-44.5 kJ/mol, Eksoterm)": (40.00, -44.5),
    "CaCl₂ — Kalsium Klorida (-81.3 kJ/mol, Eksoterm)": (110.98, -81.3),
    "NH₄NO₃ — Amonium Nitrat (+25.7 kJ/mol, Endoterm)": (80.04, 25.7),
}

def solve_equilibrium(m_metal, c_metal, t_metal, m_water, t_water, state, m_salt=0.0, mr_salt=58.44, dh_sol=0.0):
    if state == "Larutan (aq)":
        c_liq = c_aq
        t_freeze, t_boil = -2.0, 101.5
        liq_label = "Larutan (aq)"
        m_sample = m_water + m_salt
        mol_salt = m_salt / mr_salt
        q_reaksi = -mol_salt * (dh_sol * 1000.0)
    else:
        c_liq = c_water
        t_freeze, t_boil = 0.0, 100.0
        liq_label = "Air Cair"
        m_sample = m_water
        mol_salt = 0.0
        q_reaksi = 0.0

    h_metal = m_metal * c_metal * (t_metal - t_freeze)
    if state == "Padat":
        h_water = m_sample * c_ice * (t_water - t_freeze) - (m_sample * L_fusion)
    elif state in ["Cair", "Larutan (aq)"]:
        h_water = m_sample * c_liq * (t_water - t_freeze)
    else:
        h_water = (m_sample * c_liq * (t_boil - t_freeze)) + (m_sample * L_vapor) + (m_sample * c_steam * (t_water - t_boil))

    h_total = h_metal + h_water + q_reaksi

    h_melt_start = -m_sample * L_fusion
    h_boil_start = (m_metal * c_metal + m_sample * c_liq) * (t_boil - t_freeze)
    h_boil_end = h_boil_start + (m_sample * L_vapor)

    if state == "Padat":
        h_laten_awal = -m_sample * L_fusion
    elif state == "Gas":
        h_laten_awal = m_sample * L_vapor
    else:
        h_laten_awal = 0.0

    final_state = f"100% {liq_label}"

    if h_total < h_melt_start:
        t_final = t_freeze + (h_total + m_sample * L_fusion) / (m_metal * c_metal + m_sample * c_ice)
        final_state = "100% Es Padat"
        h_laten_akhir = -m_sample * L_fusion
    elif h_total <= 0:
        t_final = t_freeze
        ice_left = -h_total / L_fusion
        final_state = f"Campuran Es dan {liq_label} (Sisa Es {ice_left:.1f}g)"
        h_laten_akhir = -ice_left * L_fusion
    elif h_total < h_boil_start:
        t_final = t_freeze + h_total / (m_metal * c_metal + m_sample * c_liq)
        final_state = f"100% {liq_label}"
        h_laten_akhir = 0.0
    elif h_total <= h_boil_end:
        t_final = t_boil
        steam_made = (h_total - h_boil_start) / L_vapor
        final_state = f"Campuran Mendidih ({steam_made:.1f}g Uap Air)"
        h_laten_akhir = steam_made * L_vapor
    else:
        t_final = t_boil + (h_total - h_boil_end) / (m_metal * c_metal + m_sample * c_steam)
        final_state = "100% Uap Air"
        h_laten_akhir = m_sample * L_vapor

    q_metal = abs(m_metal * c_metal * (t_final - t_metal))
    q_laten = abs(h_laten_akhir - h_laten_awal)
    q_net_sample = abs((m_metal * c_metal * (t_metal - t_final)) + q_reaksi)
    q_sensibel = max(0.0, q_net_sample - q_laten)

    return t_final, q_metal, final_state, q_sensibel, q_laten, q_reaksi, mol_salt

st.set_page_config(page_title="Simulator Kalorimetri", layout="wide")
st.title("Simulator Kalorimetri Interaktif")

st.sidebar.header("1. Sampel Logam Panas")
m_metal = st.sidebar.slider("Massa Logam (g)", 10, 500, 100)
t_metal = st.sidebar.slider("Suhu Awal Logam (°C)", 20, 300, 150)
metals = {"Tembaga (0.385)": 0.385, "Aluminium (0.897)": 0.897, "Besi (0.449)": 0.449}
c_metal = metals[st.sidebar.selectbox("Jenis c Logam (c dalam J/g°C)", list(metals.keys()))]

st.sidebar.header("2. Sampel Air / Larutan")
m_water = st.sidebar.slider("Massa Air Pelarut (g)", 50, 1000, 250)
state = st.sidebar.selectbox("Keadaan Awal", ["Padat", "Cair", "Larutan (aq)", "Gas"], index=2)

m_salt, mr_salt, dh_sol = 0.0, 58.44, 0.0
salt_name = ""
if state == "Larutan (aq)":
    st.sidebar.subheader("Zat Terlarut (Pelarutan Garam)")
    salt_name = st.sidebar.selectbox("Pilih Senyawa", list(SALTS.keys()), index=1)
    mr_salt, dh_sol = SALTS[salt_name]
    m_salt = st.sidebar.slider("Massa Zat Terlarut (g)", 0, 100, 20)

if state == "Padat":
    t_water = st.sidebar.slider("Suhu Awal Es (°C)", -30, 0, -10)
elif state in ["Cair", "Larutan (aq)"]:
    t_water = st.sidebar.slider(f"Suhu Awal {state} (°C)", 0, 100, 25)
else:
    t_water = st.sidebar.slider("Suhu Awal Uap Air (°C)", 100, 150, 110)

t_final, q_metal, final_state, q_sensibel, q_laten, q_reaksi, mol_salt = solve_equilibrium(
    m_metal, c_metal, t_metal, m_water, t_water, state, m_salt, mr_salt, dh_sol
)

col1, col2, col3 = st.columns(3)
col1.metric("Suhu Equilibrium (Tf)", f"{t_final:.2f} °C")
col2.metric("Kalor Logam (|q logam|)", f"{q_metal:,.1f} J")
col3.metric("Kalor Reaksi (q pelarutan)", f"{q_reaksi:+,.1f} J")
st.info(f"**Keadaan Akhir:** {final_state}")

st.divider()

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.subheader("Kurva Perubahan Suhu")
    time = np.linspace(0, 60, 100)
    k = 0.08
    temp_metal_curve = t_final + (t_metal - t_final) * np.exp(-k * time)
    temp_water_curve = t_final + (t_water - t_final) * np.exp(-k * time)

    fig1, ax1 = plt.subplots()
    ax1.plot(time, temp_metal_curve, label="Sampel Logam", color="crimson", linewidth=2)
    ax1.plot(time, temp_water_curve, label=f"Sampel ({state})", color="royalblue", linewidth=2)
    ax1.axhline(t_final, color="gray", linestyle="--", label=f"Equilibrium ({t_final:.1f} °C)")
    ax1.set_xlabel("Waktu (detik)")
    ax1.set_ylabel("Suhu (°C)")
    ax1.legend()
    st.pyplot(fig1)

with chart_col2:
    st.subheader("Distribusi Energi Termal")
    fig2, ax2 = plt.subplots()
    kategori = ["Kalor Sensibel\n(Suhu)", "Kalor Laten\n(Wujud)", "Kalor Reaksi\n(Pelarutan)"]
    nilai_energi = [q_sensibel, q_laten, abs(q_reaksi)]
    warna = ["#2b8cbe", "#f03b20", "#31a354" if q_reaksi >= 0 else "#756bb1"]
    bars = ax2.bar(kategori, nilai_energi, color=warna, width=0.5)
    ax2.set_ylabel("Besar Energi (Joule)")
    max_y = max(max(nilai_energi) * 1.25, 100)
    ax2.set_ylim(0, max_y)

    for bar in bars:
        tinggi = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2, tinggi + (max_y * 0.03),
                 f"{tinggi:,.1f} J", ha="center", fontweight="bold", fontsize=9)
    st.pyplot(fig2)

with st.expander("Lihat Langkah Perhitungan Termokimia"):
    st.markdown("### 1. Asas Black & Kalor Reaksi")
    st.latex(r"q_{\text{logam}} + q_{\text{larutan}} + q_{\text{reaksi}} = 0")

    st.markdown("### 2. Kalor pada Logam ($q = m \cdot c \cdot \Delta T$)")
    delta_t_metal = t_final - t_metal
    q_logam_signed = m_metal * c_metal * delta_t_metal
    st.write(f"- Massa logam ($m$) = **{m_metal} g**, Kalor jenis ($c$) = **{c_metal} J/g°C**")
    st.latex(rf"q_{{\text{{logam}}}} = {m_metal} \times {c_metal} \times ({t_final:.2f} - {t_metal}) = {q_logam_signed:,.1f}\text{{ J}}")

    if state == "Larutan (aq)":
        st.markdown("### 3. Kalor Pelarutan Garam ($q_{\text{reaksi}} = -n \cdot \Delta H_{\text{sol}}$)")
        st.write(f"- Senyawa: **{salt_name.split('—')[0].strip()}** ($M_r = {mr_salt}\text{{ g/mol}}$, $\Delta H_{{\text{{sol}}}} = {dh_sol:+.1f}\text{{ kJ/mol}}$)")
        st.write(f"- Jumlah mol ($n$) = $\\frac{{{m_salt}\text{{ g}}}}{{{mr_salt}\text{{ g/mol}}}} = {mol_salt:.3f}\text{{ mol}}$")
        st.latex(rf"q_{{\text{{reaksi}}}} = -{mol_salt:.3f}\text{{ mol}} \times ({dh_sol:+.1f} \times 1000\text{{ J/mol}}) = {q_reaksi:+,.1f}\text{{ J}}")

    st.markdown("### 4. Pembagian Energi pada Sampel")
    c_aktif = c_aq if state == "Larutan (aq)" else c_water
    st.write(f"- Massa total sampel = **{m_water + m_salt:.1f} g** (Kalor jenis cair = **{c_aktif} J/g°C**)")
    st.write(f"- **Kalor Sensibel** (mengubah suhu): **{q_sensibel:,.1f} J**")
    st.write(f"- **Kalor Laten** (perubahan wujud): **{q_laten:,.1f} J**")
