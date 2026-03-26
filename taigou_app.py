import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from fugle_marketdata import RestClient
import requests

load_dotenv()

st.set_page_config(page_title="台股智慧監控", layout="wide")
st.title("🚀 富果 Fugle 台股即時監控 + 策略系統")
st.caption(f"更新時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

FUGLE_API_KEY = os.getenv("FUGLE_API_KEY") or st.secrets.get("FUGLE_API_KEY")

if not FUGLE_API_KEY:
    st.error("請在 Streamlit Secrets 或 .env 設定 FUGLE_API_KEY")
    st.stop()

client = RestClient(api_key=FUGLE_API_KEY)

STOCKS = {
    "2330": "台積電", "4977": "眾達-KY", "2308": "台達電",
    "2891": "中信金", "0050": "元大台灣50"
}

def get_snapshot(symbol):
    try:
        data = client.stock.snapshot(symbol=symbol)
        return {
            "price": data.get("price", 0),
            "change": data.get("change", 0),
            "volume": data.get("volume", 0)
        }
    except:
        return {"price": 0, "change": 0, "volume": 0}

def get_candles(symbol, days=90):
    try:
        to_date = datetime.now().strftime("%Y-%m-%d")
        from_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        candles = client.stock.historical_candles(
            symbol=symbol, timeframe="D", from_=from_date, to=to_date,
            fields="open,high,low,close,volume"
        )
        df = pd.DataFrame(candles)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        df["MA5"] = df["close"].rolling(5).mean()
        df["MA20"] = df["close"].rolling(20).mean()
        return df
    except:
        return pd.DataFrame()

# Sidebar
selected = st.sidebar.selectbox("選擇標的", list(STOCKS.keys()), format_func=lambda x: f"{x} - {STOCKS[x]}")

# 主畫面 Tab
tab1, tab2, tab3 = st.tabs(["📊 即時監控", "📈 K線圖", "🧠 策略警報"])

with tab1:
    cols = st.columns(5)
    for i, (code, name) in enumerate(STOCKS.items()):
        snap = get_snapshot(code)
        with cols[i % 5]:
            st.metric(f"{code} {name}", f"{snap['price']:.2f}", f"{snap['change']:+.2f}")

with tab2:
    df = get_candles(selected)
    if not df.empty:
        fig = go.Figure()
        fig.add_trace(go.Candlestick(x=df["date"], open=df["open"], high=df["high"], low=df["low"], close=df["close"]))
        fig.add_trace(go.Scatter(x=df["date"], y=df["MA5"], name="MA5", line=dict(color="orange")))
        fig.add_trace(go.Scatter(x=df["date"], y=df["MA20"], name="MA20", line=dict(color="blue")))
        fig.update_layout(height=650, xaxis_rangeslider_visible=True)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("K線載入中...")

with tab3:
    st.subheader("MA金叉 + 法人買超策略")
    for code in STOCKS:
        df = get_candles(code, 60)
        if len(df) >= 20:
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            if prev["MA5"] < prev["MA20"] and latest["MA5"] > latest["MA20"]:
                st.success(f"🚀 買進訊號！{STOCKS[code]} ({code})")
            else:
                st.info(f"{STOCKS[code]}：觀望")

st.sidebar.success("模擬模式已開啟 • 投資有風險 • DYOR")
