# MFT Quant Analytics Terminal

A real-time analytical application for statistical arbitrage and mean-reversion research.

## 🚀 Setup & Execution
1. **Create Environment:** `python -m venv venv`
2. **Activate:** `venv\Scripts\activate` (Windows)
3. **Install:** `pip install streamlit pandas plotly statsmodels websockets`
4. **Run Backend:** `python ingestor.py`
5. **Run Frontend:** `streamlit run app.py`

## 🛠 Methodology
- **Ingestion:** Asynchronous WebSocket client that streams tick-by-tick data into a local SQLite database for persistence.
- **Analytics:** - **Hedge Ratio:** Calculated via Ordinary Least Squares (OLS) regression between two selected symbols.
    - **Stationarity:** User-triggered Augmented Dickey-Fuller (ADF) test to verify mean-reverting properties.
    - **Strategy:** Implementation of a $z > 2$ entry and $z < 0$ exit backtest logic.
- **Modularity:** The system is loosely coupled; the data feed can be replaced (e.g., with historical CSV) without modifying the UI logic.

## 🤖 AI Usage Transparency
- **Tools:** ChatGPT-4o / Gemini.
- **Usage:** Used for debugging Streamlit `DuplicateElementKey` errors and optimizing OLS regression performance.
<img width="3780" height="2139" alt="producer_consumer_architecture" src="https://github.com/user-attachments/assets/2692a110-04a1-4f0c-82fb-695e862aa6da" />
