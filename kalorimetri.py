import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

c_ice, c_water, c_steam = 2.09, 4.184, 2.01
L_fusion, L_vapor = 334.0, 2260.0

def calc_enthalpy(mass_g, temp_c, state="cair"):
    if state == "Padat":
        return mass_g * c_ice * temp_c - (mass_g * L_fusion)
    elif state == "Cair":
        return mass_g * c_water * temp_c
    elif state == "Gas":
        return (mass_g * c_water * 100) + (mass_g * L_vapor) + (mass_g * c_steam * (temp_c - 100))

def solve_equilibrium(m_metal, c_metal, t_metal, m_water, t_water, state):
    h_metal = m_metal * c_metal * t_metal
    h_water = calc_enthalpy(m_water, t_water, state)
    h_total = h_metal + h_water

    h_melt_start = -m_water * L_fusion
    h_boil_start = (m_metal * c_metal + m_water * c_water) * 100
    h_boil_end = h_boil_start + (m_water * L_vapor)

    if state == "Padat":
        h_laten_awal = -m_water * L_fusion
    elif state == "Gas":
        h_laten_awal = m_water * L_vapor
    else:
        h_laten_awal = 0.0

    final_state = "100% Air Cair"

    if h_total < h_melt_start:
        t_final = (h_total + m_water * L_fusion) / (m_metal * c_metal + m_water * c_ice)
        final_state = "100% Es Padat"
        h_laten_akhir = -m_water * L_fusion
    elif h_total <= 0:
        t_final = 0.0
        ice_left = -h_total / L_fusion
        final_state = f"Campuran Es dan Air (Sisa Es {ice_left:.1f}g)"
        h_laten_akhir = -ice_left * L_fusion
    elif h_total < h_boil_start:
        t_final = h_total / (m_metal * c_metal + m_water * c_water)
        final_state = "100% Air Cair"
        h_laten_akhir = 0.0
    elif h_total <= h_boil_end:
        t_final = 100.0
        steam_made = (h_total - h_boil_start) / L_vapor
        final_state = f"Campuran Mendidih ({steam_made:.1f}g Uap Air)"
        h_laten_akhir = steam_made * L_vapor
    else:
        t_final = 100.0 + (h_total - h_boil_end) / (m_metal * c_metal + m_water * c_steam)
        final_state = "100% Uap Air"
        h_laten_akhir = m_water * L_vapor

    q_transferred = abs(m_metal * c_metal * (t_final - t_metal))
    q_laten = abs(h_laten_akhir - h_laten_awal)
    q_sensibel = max(0.0, q_transferred - q_laten)

    return t_final, q_transferred, final_state, q_sensibel, q_laten

st.set_page_config(page_title="Simulator Kalorimetri", layout="wide")
st.title("Simulator Kalorimetri Interaktif")

st.sidebar.header("Sampel Logam Panas")
m_metal = st.sidebar.slider("Massa Logam (g)", 10, 500, 100)
t_metal = st.sidebar.slider("Suhu Logam Awal (°C)", 20, 300, 150)
metals = {"Tembaga (0.385)": 0.385, "Aluminium (0.897)": 0.897, "Besi (0.449)": 0.449}
c_metal = metals[st.sidebar.selectbox("Jenis Logam (c dalam J/g°C)", list(metals.keys()))]

st.sidebar.header("Sampel Air")
m_water = st.sidebar.slider("Massa Air (g)", 50, 1000, 250)
state = st.sidebar.selectbox("Keadaan Awal", ["Padat", "Cair", "Gas"], index=1)

if state == "Padat":
    t_water = st.sidebar.slider("Suhu Awal Es (°C)", -30, 0, -10)
elif state == "Cair":
    t_water = st.sidebar.slider("Suhu Awal Air (°C)", 0, 100, 22)
else:
    t_water = st.sidebar.slider("Suhu Awal Uap Air (°C)", 100, 150, 110)

t_final, q_transferred, final_state, q_sensibel, q_laten = solve_equilibrium(m_metal, c_metal, t_metal, m_water, t_water, state)

col1, col2 = st.columns(2)
col1.metric("Suhu Equilibrium", f"{t_final:.2f} °C")
col2.metric("Suhu Dipindahkan", f"{q_transferred:,.1f} J")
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
    ax1.plot(time, temp_water_curve, label="Sampel Air", color="royalblue", linewidth=2)
    ax1.axhline(t_final, color="gray", linestyle="--", label=f"Equilibrium ({t_final:.1f} °C)")
    ax1.set_xlabel("Waktu (detik)")
    ax1.set_ylabel("Suhu (°C)")
    ax1.legend()
    st.pyplot(fig1)

with chart_col2:
    st.subheader("Distribusi Energi Termal pada Air")
    fig2, ax2 = plt.subplots()
    kategori = ["Kalor Sensibel\n(Perubahan Suhu)", "Kalor Laten\n(Perubahan Wujud)"]
    nilai_energi = [q_sensibel, q_laten]
    bars = ax2.bar(kategori, nilai_energi, color=["#2b8cbe", "#f03b20"], width=0.5)
    ax2.set_ylabel("Energi (Joule)")
    ax2.set_ylim(0, max(q_transferred * 1.2, 100))

    for bar in bars:
        tinggi = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2, tinggi + (q_transferred * 0.03), f"{tinggi:,.1f} J", ha="center", fontweight="bold")
    st.pyplot(fig2)

with st.expander("Lihat Langkah Perhitungan Termokimia"):
    st.markdown("### 1. Asas Black (Kekekalan Energi)")
    st.latex(r"q_{\text{lepas}} + q_{\text{terima}} = 0 \implies |q_{\text{logam}}| = |q_{\text{air}}|")

    st.markdown("### 2. Kalor pada Logam ($q = m \cdot c \cdot \Delta T$)")
    delta_t_metal = t_final - t_metal
    st.write(f"- Massa logam ($m$) = **{m_metal} g**, Kalor jenis ($c$) = **{c_metal} J/g°C**")
    st.write(f"- Perubahan suhu ($\Delta T$) = ${t_final:.2f}^\circ\text{{C}} - {t_metal}^\circ\text{{C}} = {delta_t_metal:.2f}^\circ\text{{C}}$")
    st.latex(rf"q_{{\text{{logam}}}} = {m_metal} \times {c_metal} \times ({delta_t_metal:.2f}) = {-q_transferred:,.1f}\text{{ J}}")

    st.markdown("### 3. Pembagian Energi pada Sampel Air")
    st.write(f"- **Kalor Sensibel** (mengubah suhu air/es/uap): **{q_sensibel:,.1f} J**")
    st.write(f"- **Kalor Laten** (melebur es $L_f = 334\text{{ J/g}}$ atau menguapkan air $L_v = 2260\text{{ J/g}}$): **{q_laten:,.1f} J**")
    st.write(f"- **Total Kalor Diterima/Dilepas Air**: **{q_sensibel + q_laten:,.1f} J**")
