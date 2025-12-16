# import streamlit as st
# import pandas as pd
# import sqlite3
# import plotly.graph_objects as go
# from analytics_utils import compute_hedge_ratio, run_adf_test, run_backtest
# import time

# # Page Config [cite: 22, 26, 46]
# st.set_page_config(layout="wide", page_title="MFT Quant Terminal", page_icon="📈")

# # --- UI Header ---
# st.title("🚀 Quant Developer Analytics Terminal")
# st.markdown("---")

# # --- Sidebar Controls [cite: 25] ---
# st.sidebar.header("Control Panel")
# sym_options = ["BTCUSDT", "ETHUSDT"]
# selected_syms = st.sidebar.multiselect("Pair Selection", sym_options, default=sym_options)
# timeframe = st.sidebar.selectbox("Resampling Timeframe [cite: 14]", ["1s", "10s", "1m", "5m"], index=1)
# z_thresh = st.sidebar.slider("Z-Score Entry Threshold [cite: 19]", 1.0, 3.5, 2.0)

# def load_data():
#     """Ingest tick data from local storage [cite: 13, 57]"""
#     try:
#         conn = sqlite3.connect("data/ticks.db")
#         df = pd.read_sql("SELECT * FROM ticks", conn, parse_dates=['ts'])
#         conn.close()
#         return df
#     except:
#         return pd.DataFrame()

# # Use a fragment to refresh only the dashboard content every 1 second 
# @st.fragment(run_every=1)
# def update_dashboard():
#     df_raw = load_data()
    
#     if len(df_raw) < 5:
#         st.info("Waiting for live data from ingestor.py...")
#         return

#     # Data Processing: Resampling and Pivot [cite: 14, 15, 47]
#     df_pivot = df_raw.pivot_table(index='ts', columns='symbol', values='price').ffill()
#     df_res = df_pivot.resample(timeframe).last().ffill().dropna()

#     if len(selected_syms) == 2:
#         s1, s2 = selected_syms[0], selected_syms[1]
#         hr, spread, z = compute_hedge_ratio(df_res, s1, s2)
#         signals = run_backtest(z, z_thresh)

#         # Row 1: Live Key Stats [cite: 17, 24]
#         c1, c2, c3, c4 = st.columns(4)
#         c1.metric(f"{s1} Price", f"${df_res[s1].iloc[-1]:.2f}")
#         c2.metric("Hedge Ratio (OLS) [cite: 15]", f"{hr:.4f}")
#         c3.metric("Spread Z-Score [cite: 15]", f"{z.iloc[-1]:.2f}")
        
#         pos = "NEUTRAL"
#         if signals.iloc[-1] == 1: pos = "LONG SPREAD"
#         elif signals.iloc[-1] == -1: pos = "SHORT SPREAD"
#         c4.metric("Position Signal [cite: 29]", pos)

#         # Row 2: Interactive Visualization [cite: 16, 24, 26]
#         tab1, tab2, tab3 = st.tabs(["Spread Analysis", "Backtest Signals", "Raw Resampled Data"])
        
#         with tab1:
#             fig_z = go.Figure()
#             fig_z.add_trace(go.Scatter(x=z.index, y=z, name="Z-Score", line=dict(color='#00ffcc')))
#             fig_z.add_hline(y=z_thresh, line_dash="dash", line_color="red")
#             fig_z.add_hline(y=-z_thresh, line_dash="dash", line_color="red")
#             fig_z.update_layout(title="Rolling Z-Score (Mean Reversion) [cite: 15]", template="plotly_dark", height=400)
#             st.plotly_chart(fig_z, key="z_chart_static") # No loop, so static key works

#         with tab2:
#             fig_sig = go.Figure()
#             fig_sig.add_trace(go.Scatter(x=signals.index, y=signals, name="Position", fill='tozeroy'))
#             fig_sig.update_layout(title="Strategy Exposure [cite: 29]", template="plotly_dark", height=400)
#             st.plotly_chart(fig_sig, key="backtest_chart_static")

#         with tab3:
#             # Table displaying stats in time-series [cite: 33]
#             st.dataframe(df_res.tail(10), use_container_width=True)

#         # Row 3: Control Buttons and Export [cite: 20, 25, 33]
#         exp1, exp2 = st.columns(2)
#         with exp1:
#             if st.button("Trigger ADF Test [cite: 25]"):
#                 adf = run_adf_test(spread)
#                 st.write(f"**ADF Stat:** {adf['test_stat']:.4f} | **p-value:** {adf['p_value']:.4f}")
#         with exp2:
#             csv = df_res.to_csv().encode('utf-8')
#             st.download_button("📥 Download Data [cite: 20]", data=csv, file_name="analytics.csv", mime="text/csv")

# # Run the fragment
# update_dashboard()

import streamlit as st
import pandas as pd
import sqlite3
import plotly.graph_objects as go
from analytics_utils import compute_hedge_ratio, run_adf_test, run_backtest, compute_rolling_corr
import time

st.set_page_config(layout="wide", page_title="MFT Quant Terminal", page_icon="📈")

# --- UI Header ---
st.title("🚀 Quant Developer Analytics Terminal")

# --- Sidebar Controls ---
st.sidebar.header("Data Sources")

# [Requirement: OHLC Upload] - Handles CSV or Excel
uploaded_file = st.sidebar.file_uploader("📂 Upload OHLC CSV (Optional)", type=['csv'])

st.sidebar.markdown("---")
st.sidebar.header("Live Terminal Settings")
sym_options = ["BTCUSDT", "ETHUSDT"]
selected_syms = st.sidebar.multiselect("Pair Selection", sym_options, default=sym_options)
timeframe = st.sidebar.selectbox("Resampling Timeframe", ["1s", "10s", "1m", "5m"], index=1)
rolling_window = st.sidebar.number_input("Rolling Correlation Window", min_value=5, max_value=500, value=30)
z_thresh = st.sidebar.slider("Z-Score Entry Threshold", 1.0, 3.5, 2.0)

def load_live_data():
    try:
        conn = sqlite3.connect("data/ticks.db")
        df = pd.read_sql("SELECT * FROM ticks", conn, parse_dates=['ts'])
        conn.close()
        return df
    except:
        return pd.DataFrame()

# Main Application Logic
@st.fragment(run_every=1)
def update_dashboard():
    # Priority: Use uploaded file if available, otherwise use live database
    if uploaded_file is not None:
        df_raw = pd.read_csv(uploaded_file, parse_dates=True)
        st.sidebar.success("Using Uploaded OHLC Data")
    else:
        df_raw = load_live_data()

    if len(df_raw) < 5:
        st.info("Waiting for data... Ensure ingestor.py is running or upload a file.")
        return

    # Processing
    df_pivot = df_raw.pivot_table(index='ts', columns='symbol', values='price').ffill()
    df_res = df_pivot.resample(timeframe).last().ffill().dropna()

    if len(selected_syms) == 2:
        s1, s2 = selected_syms[0], selected_syms[1]
        hr, spread, z = compute_hedge_ratio(df_res, s1, s2)
        roll_corr = compute_rolling_corr(df_res, s1, s2, window=rolling_window)
        signals = run_backtest(z, z_thresh)

        # Layout: Metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(f"{s1} Price", f"${df_res[s1].iloc[-1]:.2f}")
        m2.metric("Hedge Ratio", f"{hr:.4f}")
        m3.metric("Live Z-Score", f"{z.iloc[-1]:.2f}")
        m4.metric("Rolling Corr", f"{roll_corr.iloc[-1]:.2f}")

        # Tabs for different Analytics [Requirement: Interactive Visuals]
        tab1, tab2, tab3, tab4 = st.tabs(["Spread & Z-Score", "Rolling Correlation", "Strategy Backtest", "Data Table"])

        with tab1:
            fig_z = go.Figure()
            fig_z.add_trace(go.Scatter(x=z.index, y=z, name="Z-Score", line=dict(color='#00ffcc')))
            fig_z.add_hline(y=z_thresh, line_dash="dash", line_color="red")
            fig_z.add_hline(y=-z_thresh, line_dash="dash", line_color="red")
            fig_z.update_layout(template="plotly_dark", height=400, title="Spread Z-Score (Mean Reversion)")
            st.plotly_chart(fig_z, key="z_chart", width="stretch")

        with tab2:
            fig_corr = go.Figure()
            fig_corr.add_trace(go.Scatter(x=roll_corr.index, y=roll_corr, name="Correlation", line=dict(color='#ffa500')))
            fig_corr.update_layout(template="plotly_dark", height=400, title=f"Rolling {rolling_window}-Period Correlation")
            st.plotly_chart(fig_corr, key="corr_chart", width="stretch")

        with tab3:
            fig_sig = go.Figure()
            fig_sig.add_trace(go.Scatter(x=signals.index, y=signals, fill='tozeroy', name="Position Exposure"))
            fig_sig.update_layout(template="plotly_dark", height=400, title="Backtest Entry/Exit Signals")
            st.plotly_chart(fig_sig, key="sig_chart", width="stretch")
            
        with tab4:
            # [Requirement: Table displaying stats in time-series]
            st.dataframe(df_res.tail(50), use_container_width=True)
            csv = df_res.to_csv().encode('utf-8')
            st.download_button("📥 Export Table to CSV", data=csv, file_name="quant_export.csv", mime="text/csv")

update_dashboard()