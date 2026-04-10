import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import warnings

# Mengabaikan warning untuk tampilan yang lebih bersih
warnings.filterwarnings('ignore')

# ============================================================================
# 1. KONFIGURASI APLIKASI STREAMLIT
# ============================================================================
st.set_page_config(
    page_title="Simulasi Monte Carlo - Estimasi Waktu Proyek (Bulan)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS untuk tampilan UI yang modern
st.markdown("""
<style>
    .main-header { font-size: 2.5rem; color: #1E3A8A; text-align: center; margin-bottom: 1rem; }
    .sub-header { font-size: 1.5rem; color: #3B82F6; margin-top: 1.5rem; }
    .metric-card { background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%); color: white; padding: 1.2rem; border-radius: 12px; text-align: center; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
    
    /* Deadline Analysis Box Styles */
    .status-safe { background-color: #f0fdf4; border-left: 5px solid #22c55e; padding: 1.5rem; border-radius: 8px; color: #166534; }
    .status-warning { background-color: #fffbeb; border-left: 5px solid #f59e0b; padding: 1.5rem; border-radius: 8px; color: #92400e; }
    .status-danger { background-color: #fef2f2; border-left: 5px solid #ef4444; padding: 1.5rem; border-radius: 8px; color: #991b1b; }
    
    .recommendation-box { background-color: #eff6ff; border-left: 5px solid #3b82f6; padding: 1.5rem; border-radius: 8px; margin-top: 1rem; color: #1e40af; }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# 2. KELAS PEMODELAN SISTEM
# ============================================================================
class ProjectStage:
    def __init__(self, name, base_params, dependencies=None):
        self.name = name
        self.optimistic = base_params['optimistic']
        self.most_likely = base_params['most_likely']
        self.pessimistic = base_params['pessimistic']
        self.dependencies = dependencies or []
        
    def sample_duration(self, n_simulations):
        return np.random.triangular(self.optimistic, self.most_likely, self.pessimistic, n_simulations)

class MonteCarloProjectSimulation:
    def __init__(self, stages_config, num_simulations=20000):
        self.stages_config = stages_config
        self.num_simulations = num_simulations
        self.stages = {name: ProjectStage(name, cfg['base_params'], cfg.get('dependencies')) 
                       for name, cfg in stages_config.items()}
    
    def run_simulation(self):
        results = pd.DataFrame(index=range(self.num_simulations))
        end_times = pd.DataFrame(index=range(self.num_simulations))
        
        for name, stage in self.stages.items():
            durations = stage.sample_duration(self.num_simulations)
            results[name] = durations
            
            if not stage.dependencies:
                start_time = 0
            else:
                start_time = end_times[stage.dependencies].max(axis=1)
            
            end_times[name] = start_time + durations
        
        results['Total_Duration'] = end_times.max(axis=1)
        return results

# ============================================================================
# 3. MAIN INTERFACE
# ============================================================================
def main():
    st.markdown('<h1 class="main-header">📊 Simulasi Monte Carlo - Estimasi Waktu Proyek</h1>', unsafe_allow_html=True)
    
    st.sidebar.header("⚙️ Parameter Proyek (Satuan: Bulan)")
    n_sim = st.sidebar.slider("Iterasi Simulasi", 1000, 50000, 20000)
    
    # Konfigurasi default disesuaikan agar total durasi realistis di atas 24 bulan
    config = {
        "Analisis": {"base_params": {"optimistic": 2, "most_likely": 3, "pessimistic": 5}},
        "Desain": {"base_params": {"optimistic": 3, "most_likely": 4, "pessimistic": 7}, "dependencies": ["Analisis"]},
        "Frontend": {"base_params": {"optimistic": 8, "most_likely": 10, "pessimistic": 15}, "dependencies": ["Desain"]},
        "Backend": {"base_params": {"optimistic": 10, "most_likely": 12, "pessimistic": 18}, "dependencies": ["Desain"]},
        "Testing": {"base_params": {"optimistic": 4, "most_likely": 5, "pessimistic": 8}, "dependencies": ["Frontend", "Backend"]},
        "Deployment": {"base_params": {"optimistic": 1, "most_likely": 2, "pessimistic": 4}, "dependencies": ["Testing"]}
    }

    # Sidebar Editor dengan validasi minimal bulan
    for stage in config.keys():
        with st.sidebar.expander(f"Edit: {stage}"):
            # Menggunakan min_value=0.5 agar user bisa input setengah bulan jika perlu, tapi angka dasar diset bulan
            config[stage]['base_params']['optimistic'] = st.number_input(f"Min Bulan ({stage})", 0.1, 100.0, float(config[stage]['base_params']['optimistic']))
            config[stage]['base_params']['most_likely'] = st.number_input(f"Likely Bulan ({stage})", 0.1, 100.0, float(config[stage]['base_params']['most_likely']))
            config[stage]['base_params']['pessimistic'] = st.number_input(f"Max Bulan ({stage})", 0.1, 150.0, float(config[stage]['base_params']['pessimistic']))

    if st.sidebar.button("🚀 Jalankan Analisis", type="primary", use_container_width=True):
        sim = MonteCarloProjectSimulation(config, n_sim)
        results = sim.run_simulation()
        total = results['Total_Duration']
        
        # Validasi Durasi Minimal 24 Bulan pada hasil simulasi
        # Jika rata-rata di bawah 24, sistem akan memberikan peringatan
        if total.mean() < 24:
            st.warning(f"⚠️ Perhatian: Rata-rata estimasi saat ini ({total.mean():.1f} bulan) berada di bawah target minimal 24 bulan. Silakan sesuaikan parameter di sidebar.")

        # --- Ringkasan Statistik Utama ---
        st.subheader("📌 Ringkasan Eksekutif (Satuan: Bulan)")
        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(f'<div class="metric-card"><h3>{total.mean():.1f} Bln</h3><p>Rata-rata Selesai</p></div>', unsafe_allow_html=True)
        c2.markdown(f'<div class="metric-card"><h3>{np.median(total):.1f} Bln</h3><p>Median Durasi</p></div>', unsafe_allow_html=True)
        c3.markdown(f'<div class="metric-card"><h3>{np.percentile(total, 80):.1f} Bln</h3><p>Confidence Level 80%</p></div>', unsafe_allow_html=True)
        c4.markdown(f'<div class="metric-card"><h3>{total.max():.1f} Bln</h3><p>Kasus Terburuk (Max)</p></div>', unsafe_allow_html=True)
        
        # --- ANALISIS DEADLINE & REKOMENDASI ---
        st.markdown('<h2 class="sub-header">🎯 Analisis Deadline & Rekomendasi</h2>', unsafe_allow_html=True)
        
        col_input, col_status = st.columns([1, 2])
        
        with col_input:
            # Default target deadline diset minimal 24 bulan
            default_deadline = max(24.0, float(round(total.mean() + 2)))
            target_deadline = st.number_input("Target Deadline Proyek (Bulan):", min_value=24.0, value=default_deadline, step=1.0)
            prob_success = (total <= target_deadline).mean() * 100
            
        with col_status:
            if prob_success >= 80:
                status_style = "status-safe"
                status_text = "✅ AMAN"
                advice = f"Dengan target {target_deadline} bulan, proyek memiliki peluang sukses sangat tinggi. Jadwal ini realistis untuk durasi jangka panjang."
            elif prob_success >= 50:
                status_style = "status-warning"
                status_text = "⚠️ WASPADA"
                advice = "Target berada di area risiko moderat. Diperlukan manajemen sumber daya yang efisien selama 2 tahun ke depan."
            else:
                status_style = "status-danger"
                status_text = "🚨 BERISIKO TINGGI"
                advice = f"Probabilitas mencapai target {target_deadline} bulan sangat rendah. Segera tinjau kembali ruang lingkup atau tambahkan tenaga kerja."
            
            st.markdown(f"""
            <div class="{status_style}">
                <h3>Status: {status_text}</h3>
                <p style="font-size: 1.2rem;">Probabilitas Selesai dalam {target_deadline} Bulan: <b>{prob_success:.1f}%</b></p>
                <p><i>{advice}</i></p>
            </div>
            """, unsafe_allow_html=True)

        # --- Tabs Visualisasi ---
        st.markdown("---")
        t1, t2, t3 = st.tabs(["📈 Distribusi Durasi", "🎯 Analisis Probabilitas", "🔍 Faktor Risiko"])
        
        with t1:
            fig_dist = px.histogram(results, x="Total_Duration", nbins=50, 
                                   title="Distribusi Frekuensi Durasi Proyek (Bulan)", 
                                   color_discrete_sequence=['#3b82f6'],
                                   labels={'Total_Duration': 'Bulan'})
            fig_dist.add_vline(x=total.mean(), line_dash="dash", line_color="red", annotation_text=f"Mean: {total.mean():.1f}")
            st.plotly_chart(fig_dist, use_container_width=True)
        
        with t2:
            sorted_data = np.sort(total)
            y_vals = np.arange(len(sorted_data)) / float(len(sorted_data))
            fig_curve = go.Figure()
            fig_curve.add_trace(go.Scatter(x=sorted_data, y=y_vals, fill='tozeroy', name='Probabilitas Kumulatif'))
            fig_curve.add_vline(x=target_deadline, line_dash="dot", line_color="red", annotation_text="Target Deadline")
            fig_curve.update_layout(title="Kurva Probabilitas Kumulatif (S-Curve)", xaxis_title="Bulan", yaxis_title="Probabilitas Selesai")
            st.plotly_chart(fig_curve, use_container_width=True)

        with t3:
            total_var = total.var()
            risk_data = {s: (results[s].cov(total) / total_var) * 100 for s in config.keys()}
            risk_df = pd.DataFrame(list(risk_data.items()), columns=['Tahap', 'Kontribusi %']).sort_values('Kontribusi %')
            
            fig_risk = px.bar(risk_df, x='Kontribusi %', y='Tahap', orientation='h', 
                             title="Kontribusi Variansi per Tahap (Bulan)",
                             color='Kontribusi %', color_continuous_scale='Blues')
            st.plotly_chart(fig_risk, use_container_width=True)
            
            max_risk_stage = risk_df.iloc[-1]['Tahap']
            st.markdown(f"""
            <div class="recommendation-box">
                <h4>💡 Rekomendasi Strategis:</h4>
                Tahap <b>{max_risk_stage}</b> memiliki dampak terbesar pada fluktuasi jadwal pembangunan jangka panjang ini. 
                Sangat disarankan untuk melakukan evaluasi berkala setiap kuartal guna memastikan proyek tetap pada jalur minimal 24 bulan.
            </div>
            """, unsafe_allow_html=True)

    else:
        st.info("👋 Selamat datang! Atur estimasi tiap tahap (dalam bulan) di sidebar dan klik 'Jalankan Analisis'.")

if __name__ == "__main__":
    main()