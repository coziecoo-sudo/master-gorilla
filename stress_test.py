import yfinance as yf
import pandas as pd
import numpy as np

def test_asset(sym, per, itv, z_th, rr=1.5):
    df = yf.Ticker(sym).history(period=per, interval=itv)
    if df is None or len(df) < 50:
        return None
    c = df['Close'].values
    h = df['High'].values
    l = df['Low'].values
    dts = df.index.date
    m = df['Close'].rolling(20).mean().values
    s = df['Close'].rolling(20).std().values

    bal, peak, mdd = 50000.0, 50000.0, 0.0
    w, ls, st, mst = 0, 0, 0, 0
    pos, sl, tp, fee = 0, 0.0, 0.0, 0.0
    rsk = 125.0
    dpnl = {}

    for i in range(22, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            if l[i] <= sl:
                p = -rsk - fee
                bal += p
                dpnl[d] += p
                ls += 1
                st += 1
                mst = max(mst, st)
                pos = 0
            elif h[i] >= tp:
                p = (rsk * rr) - fee
                bal += p
                dpnl[d] += p
                w += 1
                st = 0
                pos = 0
        elif pos == -1:
            if h[i] >= sl:
                p = -rsk - fee
                bal += p
                dpnl[d] += p
                ls += 1
                st += 1
                mst = max(mst, st)
                pos = 0
            elif l[i] <= tp:
                p = (rsk * rr) - fee
                bal += p
                dpnl[d] += p
                w += 1
                st = 0
                pos = 0

        if bal > peak:
            peak = bal
        dd = (peak - bal) / peak * 100.0
        mdd = max(mdd, dd)

        if pos == 0 and s[i] > 0 and s[i-1] > 0:
            z = (c[i] - m[i]) / s[i]
            pz = (c[i-1] - m[i-1]) / s[i-1]
            if pz < -z_th and z >= -z_th and c[i] < m[i]:
                dist = c[i] - (m[i] - s[i] * 3.0)
                if dist > 0:
                    sl = c[i] - dist
                    tp = c[i] + (dist * rr)
                    fee = (c[i] * (rsk / dist)) * 0.0006
                    pos = 1
            elif pz > z_th and z <= z_th and c[i] > m[i]:
                dist = (m[i] + s[i] * 3.0) - c[i]
                if dist > 0:
                    sl = c[i] + dist
                    tp = c[i] - (dist * rr)
                    fee = (c[i] * (rsk / dist)) * 0.0006
                    pos = -1

    tot = w + ls
    wr = round(w / tot * 100, 1) if tot > 0 else 0
    net = round(bal - 50000.0, 2)
    wd = round(min(dpnl.values()), 2) if dpnl else 0
    days = max((df.index[-1] - df.index[0]).days, 1)
    tpm = round(tot / days * 30.0, 1)
    ok = "PASS" if (net > 0 and mdd < 9.5 and wd > -2400) else "FAIL"
    l1 = f"{sym} | {itv} | Z:{z_th} | {tot} tr ({tpm}/mo)"
    l2 = f"WR:{wr}% | Net:${net} | DD:{round(mdd,1)}% | Strk:{mst} | {ok}"
    print(l1 + " | " + l2)

assets = ["BTC-USD", "ETH-USD", "SOL-USD", "GC=F", "EURUSD=X"]
print("=== LAB 1: 15-MIN HIGH FREQUENCY (60 DAYS) ===")
for a in assets:
    test_asset(a, "60d", "15m", 1.75, 1.5)

print("\n=== LAB 2: 1-HOUR MULTI-YEAR (730 DAYS / 2 YEARS) ===")
for a in assets:
    test_asset(a, "730d", "1h", 1.75, 1.5)

print("\n=== LAB 3: 1-HOUR AGGRESSIVE (730 DAYS / 2 YEARS) ===")
for a in assets:
    test_asset(a, "730d", "1h", 1.5, 1.5)

print("=== LAB COMPLETE ===")
