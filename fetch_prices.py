#!/usr/bin/env python3
"""Download daily closes for the Nifty 500, 22 sector indices and their F&O stocks
and write prices.json for the Sector RS Board.
Setup:  pip install yfinance pandas      Run:  python3 fetch_prices.py
"""
import json, sys
import pandas as pd, yfinance as yf

# Yahoo Finance tickers for the indices (best effort; edit any that print as missing).
# A missing sector index is replaced by an equal-weight index of its own stocks.
IDX = {"auto":"^CNXAUTO","bank":"^NSEBANK","financial_services":"NIFTY_FIN_SERVICE.NS","fmcg":"^CNXFMCG",
 "it":"^CNXIT","metal":"^CNXMETAL","pharma":"^CNXPHARMA","private_bank":"NIFTY_PVT_BANK.NS",
 "psu_bank":"^CNXPSUBANK","realty":"^CNXREALTY","consumer_durables":"NIFTY_CONSR_DURBL.NS",
 "oil_and_gas":"NIFTY_OIL_AND_GAS.NS","healthcare":"NIFTY_HEALTHCARE.NS","infrastructure":"^CNXINFRA",
 "energy":"^CNXENERGY","commodities":"^CNXCMDT","housing":"NIFTY_HOUSING.NS","india_consumption":"^CNXCONSUM",
 "mnc":"^CNXMNC","pse":"^CNXPSE","cpse":"NIFTY_CPSE.NS","india_defence":"NIFTY_IND_DEFENCE.NS"}
BENCH = "^CRSLDX"   # Nifty 500
SESSIONS = 330

cfg = json.load(open("constituents.json"))
ix = cfg["indices"]
stocks = sorted({s for i in ix for s in i["stocks"]})
yt = {**{"S:"+s: s+".NS" for s in stocks}, **{"I:"+k: v for k, v in IDX.items()}, "B": BENCH}
print(f"Downloading {len(yt)} series ...")
import time
for attempt in range(3):                       # Yahoo sometimes fails; retry
    raw = yf.download(list(yt.values()), period="2y", auto_adjust=True, progress=False, threads=True)["Close"]
    if raw.dropna(how="all").shape[0] > 200: break
    print("Download looked incomplete, retrying ..."); time.sleep(20)
df = pd.DataFrame({k: raw[v] for k, v in yt.items() if v in raw.columns})
if "B" not in df or df["B"].dropna().empty:
    sys.exit("Could not download the Nifty 500 benchmark (^CRSLDX). Check your connection or edit BENCH.")
df = df[df["B"].notna()].ffill(limit=5)

proxy = []
for i in ix:
    k = "I:" + i["key"]
    if k not in df or df[k].dropna().empty:
        cols = [("S:" + s) for s in i["stocks"] if ("S:" + s) in df]
        if cols:
            df[k] = 100 * (1 + df[cols].pct_change().mean(axis=1)).cumprod()
            proxy.append(i["key"])
df = df.tail(SESSIONS)
missing = [k for k in yt if k not in df or df[k].dropna().empty]
if missing: print("No data for:", ", ".join(missing))
if proxy:   print("Built equal-weight proxy for sector index:", ", ".join(proxy))

out = {"generated": str(pd.Timestamp.now().date()),
       "dates": [d.strftime("%Y-%m-%d") for d in df.index], "proxy": proxy,
       "close": {k: [None if pd.isna(v) else round(float(v), 4) for v in df[k]] for k in df.columns}}
json.dump(out, open("prices.json", "w"), separators=(",", ":"))
print(f"Wrote prices.json: {len(df)} sessions, last {out['dates'][-1]}")
