import yfinance as yf
import pandas as pd
import numpy as np

def run_audit(lbl, df, z_th, rr, fp, mode="BOTH"):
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
            go_l = mode != "SHORT" and pz < -z_th and z >= -z_th
            go_s = mode != "LONG" and pz > z_th and z <= z_th
            if go_l and c[i] < m[i]:
                dist = c[i] - (m[i] - s[i] * 3.0)
                if dist > 0:
                    sl = c[i] - dist
                    tp = c[i] + (dist * rr)
                    fee = (c[i] * (rsk / dist)) * fp
                    pos = 1
            elif go_s and c[i] > m[i]:
                dist = (m[i] + s[i] * 3.0) - c[i]
                if dist > 0:
                    sl = c[i] + dist
                    tp = c[i] - (dist * rr)
                    fee = (c[i] * (rsk / dist)) * fp
                    pos = -1

    tot = w + ls
    wr = round(w / tot * 100, 1) if tot > 0 else 0
    net = round(bal - 50000.0, 2)
    wd = round(min(dpnl.values()), 2) if dpnl else 0
    ok = "PASS" if (net > 0 and mdd < 9.5 and wd > -2400) else "FAIL"
    l1 = f"{lbl} | Tr:{tot} | WR:{wr}% | Net:${net}"
    l2 = f"DD:{round(mdd,1)}% | WD:${wd} | Strk:{mst} | {ok}"
    print(l1 + " | " + l2)

eth = yf.Ticker("ETH-USD").history(period="730d", interval="1h")
mid = len(eth) // 2

print("=== AUDIT 1: ETH YEAR 1 VS YEAR 2 (Z:1.75) ===")
run_audit("ETH Year 1", eth.iloc[:mid], 1.75, 1.5, 0.0006)
run_audit("ETH Year 2", eth.iloc[mid:], 1.75, 1.5, 0.0006)

print("\n=== AUDIT 2: ETH LONGS VS SHORTS (2 YEARS) ===")
run_audit("ETH LONG ", eth, 1.75, 1.5, 0.0006, "LONG")
run_audit("ETH SHORT", eth, 1.75, 1.5, 0.0006, "SHORT")

print("\n=== AUDIT 3: ETH Z-SCORE & RR MATRIX ===")
run_audit("Z:1.6 RR1.5", eth, 1.6, 1.5, 0.0006)
run_audit("Z:1.75 RR1.5", eth, 1.75, 1.5, 0.0006)
run_audit("Z:1.75 RR2.0", eth, 1.75, 2.0, 0.0006)
run_audit("Z:1.9 RR1.5", eth, 1.9, 1.5, 0.0006)
run_audit("Z:2.0 RR1.5", eth, 2.0, 1.5, 0.0006)

print("\n=== AUDIT 4: FOREX WITH REAL FEES (0.01%) ===")
for fx in ["EURUSD=X", "GBPUSD=X", "USDJPY=X"]:
    f_df = yf.Ticker(fx).history(period="730d", interval="1h")
    if len(f_df) > 50:
        run_audit(fx, f_df, 1.75, 1.5, 0.0001)

print("=== ROUND 2 COMPLETE ===")
