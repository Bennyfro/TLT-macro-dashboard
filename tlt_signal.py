import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
import os

# --- Pull data ---
tlt = yf.download("TLT", period="1y", interval="1d")
tnx = yf.download("^TNX", period="1y", interval="1d")  # 10Y yield proxy

# --- Clean ---
tlt = tlt.dropna()
tnx = tnx.dropna()

# --- Indicators ---
tlt["MA20"] = tlt["Close"].rolling(20, min_periods=1).mean()
tlt["MA50"] = tlt["Close"].rolling(50, min_periods=1).mean()
tnx["MA20"] = tnx["Close"].rolling(20, min_periods=1).mean()
tnx["MA50"] = tnx["Close"].rolling(50, min_periods=1).mean()

# --- Prepare signals ---
signals = []

for i in range(len(tlt)):
    if pd.isna(tlt["MA50"].iloc[i]) or pd.isna(tnx["MA50"].iloc[i]):
        continue

    tlt_close = tlt["Close"].iloc[i].item()
    tlt_ma20 = tlt["MA20"].iloc[i].item()
    tlt_ma50 = tlt["MA50"].iloc[i].item()
    tnx_close = tnx["Close"].iloc[i].item()
    tnx_ma20 = tnx["MA20"].iloc[i].item()
    tnx_ma50 = tnx["MA50"].iloc[i].item()

    score = 0
    reasons = []

    # TLT short-term
    if tlt_close > tlt_ma20:
        score += 1
        reasons.append("TLT above 20-day MA (short-term bullish)")
    else:
        score -= 1
        reasons.append("TLT below 20-day MA (short-term bearish)")

    # TLT long-term
    if tlt_close > tlt_ma50:
        score += 1
        reasons.append("TLT above 50-day MA (long-term bullish)")
    else:
        score -= 1
        reasons.append("TLT below 50-day MA (long-term bearish)")

    # TNX short-term
    if tnx_close > tnx_ma20:
        score -= 1
        reasons.append("10Y yields trending up (bearish for TLT)")
    else:
        score += 1
        reasons.append("10Y yields trending down (bullish for TLT)")

    # TNX long-term
    if tnx_close > tnx_ma50:
        score -= 1
        reasons.append("10Y yields above 50-day MA (long-term bearish for TLT)")
    else:
        score += 1
        reasons.append("10Y yields below 50-day MA (long-term bullish for TLT)")

    # Determine bias
    if score >= 2:
        bias = "BULLISH"
    elif score <= -2:
        bias = "BEARISH"
    else:
        bias = "NEUTRAL"

    signals.append({
        "Date": tlt.index[i],
        "Score": score,
        "Bias": bias,
        "Reason1": reasons[0],
        "Reason2": reasons[1],
        "Reason3": reasons[2],
        "Reason4": reasons[3]
    })

# --- Convert to DataFrame ---
signals_df = pd.DataFrame(signals)
signals_df.set_index("Date", inplace=True)

# --- Save to CSV ---
csv_file = "tlt_signals.csv"
if os.path.exists(csv_file):
    # Append only new dates
    existing = pd.read_csv(csv_file, index_col="Date", parse_dates=True)
    combined = pd.concat([existing, signals_df])
    combined = combined[~combined.index.duplicated(keep='last')]
    combined.to_csv(csv_file)
else:
    signals_df.to_csv(csv_file)

# --- Print latest signal ---
latest = signals_df.iloc[-1]
print("TLT WEEKLY MACRO SIGNAL")
print("----------------------")
print(f"Date: {latest.name.date()}")
print(f"Bias: {latest['Bias']}")
print(f"Score: {latest['Score']}")
print("Reasons:")
for r in ["Reason1", "Reason2", "Reason3", "Reason4"]:
    print(f"- {latest[r]}")

# --- Display last 10 signals as table ---
print("\nLast 10 Signals:")
print(signals_df.tail(10)[["Score", "Bias", "Reason1", "Reason2", "Reason3", "Reason4"]])

# --- Plot TLT price + MA + bias ---
plt.figure(figsize=(14,6))
plt.plot(tlt["Close"], label="TLT Close", color="blue")
plt.plot(tlt["MA20"], label="MA20", color="orange")
plt.plot(tlt["MA50"], label="MA50", color="green")

# Bias markers
colors = {"BULLISH":"green", "BEARISH":"red", "NEUTRAL":"gray"}
for idx, row in signals_df.iterrows():
    plt.scatter(idx, tlt["Close"].loc[idx], color=colors[row["Bias"]], s=50, alpha=0.6)

plt.title("TLT Price + MA20/MA50 with Bias")
plt.xlabel("Date")
plt.ylabel("Price")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()
