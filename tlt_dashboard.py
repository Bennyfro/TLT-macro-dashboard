# tlt_dashboard.py
import yfinance as yf
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter

# --- Page setup ---
st.set_page_config(page_title="TLT Macro Dashboard", layout="wide")

# --- Pull data ---
tlt = yf.download("TLT", period="1y", interval="1d")
tnx = yf.download("^TNX", period="1y", interval="1d")

# --- Clean ---
tlt = tlt.dropna()
tnx = tnx.dropna()

# --- Indicators ---
tlt["MA20"] = tlt["Close"].rolling(20).mean()
tlt["MA50"] = tlt["Close"].rolling(50).mean()
tnx["MA20"] = tnx["Close"].rolling(20).mean()
tnx["MA50"] = tnx["Close"].rolling(50).mean()

# --- Latest data ---
latest_tlt = tlt.iloc[-1]
latest_tnx = tnx.iloc[-1]

# --- Compute signal ---
score = 0
reasons = []

# TLT short-term
if latest_tlt["Close"].item() > latest_tlt["MA20"].item():
    score += 1
    reasons.append("TLT above 20-day MA (short-term bullish)")
else:
    score -= 1
    reasons.append("TLT below 20-day MA (short-term bearish)")

# TLT long-term
if latest_tlt["Close"].item() > latest_tlt["MA50"].item():
    score += 1
    reasons.append("TLT above 50-day MA (long-term bullish)")
else:
    score -= 1
    reasons.append("TLT below 50-day MA (long-term bearish)")

# TNX short-term
if latest_tnx["Close"].item() > latest_tnx["MA20"].item():
    score -= 1
    reasons.append("10Y yields trending up (bearish for TLT)")
else:
    score += 1
    reasons.append("10Y yields trending down (bullish for TLT)")

# TNX long-term
if latest_tnx["Close"].item() > latest_tnx["MA50"].item():
    score -= 1
    reasons.append("10Y yields above 50-day MA (long-term bearish for TLT)")
else:
    score += 1
    reasons.append("10Y yields below 50-day MA (long-term bullish for TLT)")

# Overall bias
if score >= 2:
    bias = "BULLISH"
elif score <= -2:
    bias = "BEARISH"
else:
    bias = "NEUTRAL"

# --- Save historical signals ---
signals_file = "tlt_signals.csv"
new_signal = pd.DataFrame({
    "Date": [latest_tlt.name.date()],
    "Score": [score],
    "Bias": [bias],
    "Reason1": [reasons[0]],
    "Reason2": [reasons[1]],
    "Reason3": [reasons[2]],
    "Reason4": [reasons[3]]
})

try:
    history = pd.read_csv(signals_file)
    if "Date" in history.columns:
        history["Date"] = pd.to_datetime(history["Date"], errors="coerce")
        history = history.dropna(subset=["Date"])
        history = history.set_index("Date")
    # Avoid duplicates
    if latest_tlt.name.date() not in history.index:
        history = pd.concat([history, new_signal.set_index("Date")])
except FileNotFoundError:
    history = new_signal.set_index("Date")

# Ensure index is datetime and drop invalid rows
history.index = pd.to_datetime(history.index, errors="coerce")
history = history[~history.index.isna()]

# Save updated history
history.to_csv(signals_file)

# --- Dashboard Layout ---
st.title("TLT Macro Dashboard")

tabs = st.tabs(["Latest Signal", "Graph", "Historical Table"])

# --- Tab 1: Latest Signal ---
with tabs[0]:
    st.subheader("Latest Signal")
    color = "green" if bias=="BULLISH" else "red" if bias=="BEARISH" else "gray"
    st.markdown(f"**Bias:** <span style='color:{color}'>{bias}</span>", unsafe_allow_html=True)
    st.markdown(f"**Score:** {score}")
    st.write("**Reasons:**")
    for r in reasons:
        r_color = "green" if "bullish" in r.lower() else "red" if "bearish" in r.lower() else "black"
        st.markdown(f"- <span style='color:{r_color}'>{r}</span>", unsafe_allow_html=True)

# --- Tab 2: Graph ---
with tabs[1]:
    st.subheader("TLT Price + Moving Averages")
    fig, ax = plt.subplots(figsize=(12,5))
    ax.plot(tlt.index, tlt["Close"], label="TLT Close", color="blue")
    ax.plot(tlt.index, tlt["MA20"], label="MA20", color="orange")
    ax.plot(tlt.index, tlt["MA50"], label="MA50", color="green")

    # Vertical markers for bias changes
    for date, row in history.iterrows():
        if row["Bias"]=="BULLISH":
            ax.axvline(date, color="green", alpha=0.2)
        elif row["Bias"]=="BEARISH":
            ax.axvline(date, color="red", alpha=0.2)

    ax.set_title("TLT Price with MA20/MA50 and Bias Markers")
    ax.set_ylabel("Price ($)")
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(DateFormatter("%b %d"))
    ax.legend()
    st.pyplot(fig)

# --- Tab 3: Historical Table ---
with tabs[2]:
    st.subheader("Historical Signals (last 50)")
    st.dataframe(history.sort_index(ascending=False).head(50))
