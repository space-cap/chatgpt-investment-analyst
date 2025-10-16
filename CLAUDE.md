# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Communication Preferences

**IMPORTANT: Always respond to the user in Korean (한글).**

## Project Overview

This is a Python-based investment analysis tool focused on comparing and optimizing portfolio allocations between ETFs (specifically QQQ and SCHD). The project analyzes historical performance, calculates risk-return metrics, and visualizes optimal portfolio mixing ratios.

## Environment Setup

Python version: 3.13.8

Virtual environment is located at `.venv/`. Activate with:
- Windows: `.venv\Scripts\activate`
- Unix/Mac: `source .venv/bin/activate`

### Dependencies

Required packages (install manually as there's no requirements.txt):
```bash
pip install yfinance pandas numpy matplotlib
```

These packages are documented in the source files themselves (see `schd_qqq_optimal_ratio.py:1`).

## Code Architecture

### Core Analysis Script: `schd_qqq_optimal_ratio.py`

This is the main analysis script that performs:

1. **Data Acquisition** (lines 9-10): Downloads adjusted close prices from Yahoo Finance using `yfinance`, accounting for dividend reinvestment
   - Default date range: 2011-10-20 (SCHD listing date) to present
   - Uses `Adj Close` prices to reflect total return with dividends reinvested

2. **Return Calculation** (lines 12-14): Computes daily returns and cumulative growth indices

3. **Portfolio Mixing** (lines 26-31): Generates 9 portfolio combinations with SCHD:QQQ ratios from 1:9 to 9:1 (10% increments)
   - Portfolios are rebalanced daily by construction (constant weight mixing of returns)

4. **Performance Metrics** (lines 44-58): Calculates annualized returns and volatility
   - Assumes 252 trading days per year
   - Generates risk-return data for both individual ETFs and mixed portfolios

5. **Visualization** (three separate plots):
   - Individual ETF cumulative returns (lines 17-24)
   - Mixed portfolio cumulative returns (lines 34-41)
   - Risk-return scatter plot (lines 61-70)

### Key Design Decisions

- **Korean Language Support**: Font configuration for Korean text display (line 3) - adjust based on system environment
- **Dividend Reinvestment**: Uses adjusted close prices to reflect true total return
- **Daily Rebalancing**: Portfolio mixing assumes daily rebalancing (theoretical, not practical)

## Running the Code

Execute the main analysis script:
```bash
python schd_qqq_optimal_ratio.py
```

This will:
1. Download historical data from Yahoo Finance
2. Display three matplotlib figures showing cumulative returns and risk-return analysis
3. No output files are generated; analysis is visual only

## Testing

No formal test suite exists in this repository.

## Known Constraints

- Requires active internet connection to download data from Yahoo Finance
- Matplotlib font configuration may need adjustment for different systems
- No command-line arguments; parameters must be modified in source code
