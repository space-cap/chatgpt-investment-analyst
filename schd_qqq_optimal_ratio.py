# pip install yfinance pandas numpy matplotlib
import yfinance as yf, pandas as pd, numpy as np, matplotlib.pyplot as plt
from pathlib import Path
plt.rcParams['font.family'] = 'DejaVu Sans'  # 한국어 표시용(환경에 따라 조정)

# reports 폴더 생성
reports_dir = Path("reports")
reports_dir.mkdir(exist_ok=True)

tickers = ["QQQ", "SCHD"]
start = "2011-10-20"  # SCHD 상장일
end = None          # 오늘

# 1) 데이터 로드(배당 재투자 반영: 'Adj Close')
px = yf.download(tickers, start=start, end=end, auto_adjust=False)["Adj Close"].dropna()

# 2) 일간 수익률 & 누적수익지수
ret = px.pct_change().dropna()
growth = (1+ret).cumprod()

# 3) 단일 ETF 누적수익 그래프
plt.figure(figsize=(10, 5))
(growth/growth.iloc[0]).plot()
plt.title("Cumulative Return (Dividends Reinvested) — QQQ vs SCHD")
plt.ylabel("Growth of $1")
plt.xlabel("Date")
plt.legend()
plt.tight_layout()
plt.savefig(reports_dir / "01_individual_etf_cumulative_return.png", dpi=300, bbox_inches='tight')
plt.close()

# 4) 혼합 포트폴리오(가중치: SCHD:QQQ = 0.1~0.9)
weights = [(w/10, 1-w/10) for w in range(1, 10)]  # (SCHD, QQQ)
mix_curves = {}
for w_s, w_q in weights:
    port_ret = ret["SCHD"]*w_s + ret["QQQ"]*w_q
    mix_curves[f"{int(w_s*10)}:{int(w_q*10)}"] = (1+port_ret).cumprod()

mix_df = pd.DataFrame(mix_curves, index=ret.index)
plt.figure(figsize=(10, 5))
(mix_df/mix_df.iloc[0]).plot()
plt.title("Cumulative Return by Mix — SCHD:QQQ")
plt.ylabel("Growth of $1")
plt.xlabel("Date")
plt.legend(title="SCHD:QQQ", ncol=3, fontsize=9)
plt.tight_layout()
plt.savefig(reports_dir / "02_mixed_portfolio_cumulative_return.png", dpi=300, bbox_inches='tight')
plt.close()


# 5) 변동성-수익(연율) 산점도: 단일 & 혼합 비교
def ann_metrics(r):
    mu = r.mean()*252
    vol = r.std()*np.sqrt(252)
    return mu, vol


rows = []
# 단일
for t in tickers:
    mu, vol = ann_metrics(ret[t])
    rows.append({"Label": t, "Return(ann%)": mu*100, "Vol(ann%)": vol*100})
# 혼합
for w_s, w_q in weights:
    pr = ret["SCHD"]*w_s + ret["QQQ"]*w_q
    mu, vol = ann_metrics(pr)
    rows.append({"Label": f"{int(w_s*10)}:{int(w_q*10)}", "Return(ann%)": mu*100, "Vol(ann%)": vol*100})

scatter = pd.DataFrame(rows)
plt.figure(figsize=(8, 6))
for _, r in scatter.iterrows():
    plt.scatter(r["Vol(ann%)"], r["Return(ann%)"])
    plt.text(r["Vol(ann%)"]*1.002, r["Return(ann%)"]*1.002, r["Label"], fontsize=8)
plt.xlabel("Annualized Volatility (%)")
plt.ylabel("Annualized Return (%)")
plt.title("Risk–Return Map — SCHD/QQQ & Mixes")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(reports_dir / "03_risk_return_scatter.png", dpi=300, bbox_inches='tight')
plt.close()

print(f"\nAll graphs saved to '{reports_dir}' folder:")
print(f"  - 01_individual_etf_cumulative_return.png")
print(f"  - 02_mixed_portfolio_cumulative_return.png")
print(f"  - 03_risk_return_scatter.png")
