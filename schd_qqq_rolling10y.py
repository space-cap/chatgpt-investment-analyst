# -*- coding: utf-8 -*-
"""
SCHD + QQQ Historical Analysis with Rolling 10-Year Windows
-----------------------------------------------------------
Requirements:
    pip install yfinance pandas numpy matplotlib

What this script does:
1) Downloads Adjusted Close (total-return proxy incl. dividends) for SCHD, QQQ.
2) Computes daily returns, cumulative growth, and fixed mixes (SCHD:QQQ = 10:0 ... 0:10).
3) For each rolling 10-year window:
   - annualized return, volatility, Sharpe (rf=0) for each mix,
   - Sharpe-optimal weight (continuous) between SCHD & QQQ.
4) Plots:
   - cumulative growth curves since SCHD inception (2011-10-20),
   - risk–return scatter for discrete mixes on full period,
   - time series of rolling 10y optimal SCHD weight,
   - box plots of 10y annualized returns for each discrete mix.
5) Exports CSVs and PNGs.

Author: ChatGPT
"""

import os
import math
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

try:
    import yfinance as yf
except Exception as e:
    print("Please install yfinance: pip install yfinance")
    raise

# ----------------------------
# 0) Parameters
# ----------------------------
TICKERS = ["SCHD","QQQ"]
START   = "2011-10-20"   # SCHD inception
END     = None           # up to latest
ROLL_YEARS = 10
TRADING_DAYS = 252
OUTDIR = "schd_qqq_outputs"
os.makedirs(OUTDIR, exist_ok=True)

# ----------------------------
# 1) Data Download
# ----------------------------
print("Downloading Adj Close from Yahoo Finance...")
data = yf.download(TICKERS, start=START, end=END, auto_adjust=False)["Adj Close"].dropna()
data.columns.name = None
data = data.sort_index()

# ----------------------------
# 2) Returns & Growth
# ----------------------------
ret = data.pct_change().dropna()
growth = (1 + ret).cumprod()

# Save raw
data.to_csv(os.path.join(OUTDIR, "adj_close.csv"))
ret.to_csv(os.path.join(OUTDIR, "daily_returns.csv"))
growth.to_csv(os.path.join(OUTDIR, "growth_index.csv"))

# ----------------------------
# 3) Cumulative Return Plot
# ----------------------------
plt.figure(figsize=(10,5))
(growth / growth.iloc[0]).plot()
plt.title("Cumulative Return (Adj Close; Dividends Reinvested) — SCHD vs QQQ")
plt.ylabel("Growth of $1")
plt.xlabel("Date")
plt.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUTDIR, "01_cumulative_return.png"), dpi=150)
plt.close()

# ----------------------------
# 4) Fixed Mix Curves (10:0 ... 0:10)
# ----------------------------
mix_labels = []
mix_growth = pd.DataFrame(index=ret.index)
for i in range(10, -1, -1):  # 10 -> 0 (SCHD share in tenths)
    w_s = i/10
    w_q = 1 - w_s
    lab = f"{int(w_s*10)}:{int(w_q*10)}"  # SCHD:QQQ
    port_ret = ret["SCHD"]*w_s + ret["QQQ"]*w_q
    mix_growth[lab] = (1 + port_ret).cumprod()
    mix_labels.append(lab)

mix_growth.to_csv(os.path.join(OUTDIR, "mix_growth_index.csv"))

plt.figure(figsize=(10,5))
(mix_growth / mix_growth.iloc[0]).plot()
plt.title("Cumulative Return by Mix — SCHD:QQQ (10:0 ... 0:10)")
plt.ylabel("Growth of $1")
plt.xlabel("Date")
plt.legend(title="SCHD:QQQ", ncol=3, fontsize=8)
plt.tight_layout()
plt.savefig(os.path.join(OUTDIR, "02_mix_cumulative_return.png"), dpi=150)
plt.close()

# ----------------------------
# 5) Full-Period Risk–Return Scatter
# ----------------------------
def annualized_mu_sigma(r):
    mu = r.mean() * TRADING_DAYS
    sigma = r.std() * math.sqrt(TRADING_DAYS)
    return mu, sigma

rows = []
for lab in mix_labels:
    pr = mix_growth[lab].pct_change().dropna()
    mu, sig = annualized_mu_sigma(pr)
    rows.append({"Label": lab, "Ann.Return(%)": mu*100, "Ann.Vol(%)": sig*100})
# Also individual tickers
for t in TICKERS:
    mu, sig = annualized_mu_sigma(ret[t])
    rows.append({"Label": t, "Ann.Return(%)": mu*100, "Ann.Vol(%)": sig*100})

rr = pd.DataFrame(rows)
rr.to_csv(os.path.join(OUTDIR, "full_period_risk_return.csv"), index=False)

plt.figure(figsize=(8,6))
for _, r in rr.iterrows():
    plt.scatter(r["Ann.Vol(%)"], r["Ann.Return(%)"])
    plt.text(r["Ann.Vol(%)"]*1.002, r["Ann.Return(%)"]*1.002, r["Label"], fontsize=8)
plt.xlabel("Annualized Volatility (%)")
plt.ylabel("Annualized Return (%)")
plt.title("Risk–Return (Full Period) — SCHD/QQQ and Mixes")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(OUTDIR, "03_full_period_risk_return.png"), dpi=150)
plt.close()

# ----------------------------
# 6) Rolling 10-Year Analysis
# ----------------------------
window_days = ROLL_YEARS * TRADING_DAYS

def window_metrics(r):
    mu = r.mean() * TRADING_DAYS
    sig = r.std() * math.sqrt(TRADING_DAYS)
    sharpe = mu / sig if sig > 0 else np.nan
    return mu, sig, sharpe

# Rolling for discrete mixes
roll_rows = []
for lab in mix_labels:
    pr = mix_growth[lab].pct_change().dropna()
    for end_idx in range(window_days, len(pr)):
        sub = pr.iloc[end_idx-window_days:end_idx]
        mu, sig, sh = window_metrics(sub)
        roll_rows.append({
            "EndDate": pr.index[end_idx].date(),
            "Label": lab,
            "AnnReturn": mu,
            "AnnVol": sig,
            "Sharpe": sh
        })

roll_df = pd.DataFrame(roll_rows)
roll_df.to_csv(os.path.join(OUTDIR, "rolling10y_metrics_discrete.csv"), index=False)

# Rolling for continuous optimal weight (Sharpe max) between SCHD & QQQ
covw = ret.rolling(window_days).cov().dropna()
mu_roll = ret.rolling(window_days).mean() * TRADING_DAYS

opt_rows = []
for end_idx in range(window_days, len(ret)):
    end_date = ret.index[end_idx]
    mu_vec = mu_roll.iloc[end_idx]
    # 2x2 cov from the last day window
    cov_mat = covw.loc[end_date].values.reshape(len(TICKERS), len(TICKERS))
    try:
        inv = np.linalg.inv(cov_mat)
        w = inv @ mu_vec.values
        w = w / w.sum()  # long-only normalization (not enforced non-negative)
        w_schd = float(w[0]); w_qqq = float(w[1])
        # If want long-only (>=0), clip:
        w_schd = max(0.0, min(1.0, w_schd))
        w_qqq  = max(0.0, min(1.0, 1.0 - w_schd))
        # Portfolio metrics
        port_daily = ret.iloc[end_idx-window_days:end_idx] @ np.array([w_schd, w_qqq])
        mu, sig, sh = window_metrics(port_daily)
    except Exception:
        w_schd, w_qqq, mu, sig, sh = np.nan, np.nan, np.nan, np.nan, np.nan
    opt_rows.append({
        "EndDate": end_date.date(),
        "wSCHD": w_schd,
        "wQQQ": w_qqq,
        "AnnReturn": mu,
        "AnnVol": sig,
        "Sharpe": sh
    })

opt_df = pd.DataFrame(opt_rows)
opt_df.to_csv(os.path.join(OUTDIR, "rolling10y_optimal_weight.csv"), index=False)

# ----------------------------
# 7) Plots: Rolling Optimal Weight
# ----------------------------
plt.figure(figsize=(10,4))
plt.plot(pd.to_datetime(opt_df["EndDate"]), opt_df["wSCHD"]*100, label="Optimal SCHD% (Sharpe max)")
plt.ylabel("Weight (%)")
plt.xlabel("Window End Date")
plt.title("Rolling 10-Year Sharpe-Optimal Weight — SCHD share")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(OUTDIR, "04_rolling10y_optimal_weight.png"), dpi=150)
plt.close()

# ----------------------------
# 8) Box Plots: 10y Annualized Returns per Mix
# ----------------------------
box_data = [roll_df[roll_df["Label"]==lab]["AnnReturn"]*100 for lab in mix_labels]
plt.figure(figsize=(10,5))
plt.boxplot(box_data, labels=mix_labels, showmeans=True)
plt.xlabel("SCHD:QQQ Mix")
plt.ylabel("10-Year Annualized Return (%)")
plt.title("Distribution of 10y Annualized Returns by Mix (Rolling Windows)")
plt.tight_layout()
plt.savefig(os.path.join(OUTDIR, "05_box_10y_returns_by_mix.png"), dpi=150)
plt.close()

print("Done! Files saved in:", OUTDIR)
