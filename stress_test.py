import yfinance as yf
import pandas as pd

def get_4h(sym):
    df = yf.Ticker(sym).history(period="730d", interval="1h")
    if df is None or len(df) < 100:
        return None
    agg = {'Open':'first','High':'max','Low':'min','Close':'last'}
    return df.resample("4h").agg(agg).dropna()

def run_rev(sym, z_th, rr=1.5):
    df = yf.Ticker(sym).history(period="730d", interval="1h")
    if df is None or len(df) < 100:
        return
    c = df['Close'].values
    h = df['High'].values
    l = df['Low'].values
    dts = df.index.date
    m = df['Close'].rolling(20).mean().values
    s = df['Close'].rolling(20).std().values
    bal, pk, mdd = 50000.0, 50000.0, 0.0
    w, ls, pos, sl, tp, fee, rsk = 0, 0, 0, 0.0, 0.0, 0.0, 125.0
    dpnl = {}
    for i in range(22, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            if l[i] <= sl:
                p = -rsk - fee; bal += p; dpnl[d] += p
                ls += 1; pos = 0
            elif h[i] >= tp:
                p = (rsk * rr) - fee; bal += p; dpnl[d] += p
                w += 1; pos = 0
        elif pos == -1:
            if h[i] >= sl:
                p = -rsk - fee; bal += p; dpnl[d] += p
                ls += 1; pos = 0
            elif l[i] <= tp:
                p = (rsk * rr) - fee; bal += p; dpnl[d] += p
                w += 1; pos = 0
        pk = max(pk, bal)
        mdd = max(mdd, (pk - bal) / pk * 100.0)
        if pos == 0 and s[i] > 0 and s[i-1] > 0:
            z = (c[i] - m[i]) / s[i]
            pz = (c[i-1] - m[i-1]) / s[i-1]
            if pz < -z_th and z >= -z_th and c[i] < m[i]:
                dist = c[i] - (m[i] - s[i] * 3.0)
                if dist > 0:
                    sl, tp = c[i] - dist, c[i] + (dist * rr)
                    fee = (c[i] * (rsk / dist)) * 0.0006
                    pos = 1
            elif pz > z_th and z <= z_th and c[i] > m[i]:
                dist = (m[i] + s[i] * 3.0) - c[i]
                if dist > 0:
                    sl, tp = c[i] + dist, c[i] - (dist * rr)
                    fee = (c[i] * (rsk / dist)) * 0.0006
                    pos = -1
    tot = w + ls
    wr = round(w / tot * 100, 1) if tot > 0 else 0
    net = round(bal - 50000.0, 2)
    wd = round(min(dpnl.values()), 2) if dpnl else 0
    ok = "PASS" if (net > 0 and mdd < 9.5 and wd > -2400) else "FAIL"
    a = f"REV {sym} Z:{z_th} | Tr:{tot} | WR:{wr}%"
    b = f"Net:${net} | DD:{round(mdd,1)}% | {ok}"
    print(a + " | " + b)

def run_trend(sym, df):
    if df is None or len(df) < 100:
        return
    c = df['Close'].values
    h = df['High'].values
    l = df['Low'].values
    dts = df.index.date
    atr = (df['High'] - df['Low']).rolling(14).mean().values
    ema = df['Close'].ewm(span=50).mean().values
    hi20 = df['High'].rolling(20).max().shift(1).values
    lo20 = df['Low'].rolling(20).min().shift(1).values
    hi10 = df['High'].rolling(10).max().shift(1).values
    lo10 = df['Low'].rolling(10).min().shift(1).values
    bal, pk, mdd, w, ls = 50000.0, 50000.0, 0.0, 0, 0
    pos, ep, sl, units, fee, rsk = 0, 0.0, 0.0, 0.0, 0.0, 125.0
    dpnl = {}
    for i in range(55, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            ex_p = max(sl, lo10[i])
            if l[i] <= ex_p:
                p = (ex_p - ep) * units - fee
                bal += p; dpnl[d] += p
                if p > 0: w += 1
                else: ls += 1
                pos = 0
        elif pos == -1:
            ex_p = min(sl, hi10[i])
            if h[i] >= ex_p:
                p = (ep - ex_p) * units - fee
                bal += p; dpnl[d] += p
                if p > 0: w += 1
                else: ls += 1
                pos = 0
        pk = max(pk, bal)
        mdd = max(mdd, (pk - bal) / pk * 100.0)
        if pos == 0 and atr[i] > 0:
            if c[i] > hi20[i] and c[i] > ema[i]:
                ep = c[i]; dist = atr[i] * 2.0; sl = ep - dist
                units = rsk / dist
                fee = (ep * units) * 0.0006; pos = 1
            elif c[i] < lo20[i] and c[i] < ema[i]:
                ep = c[i]; dist = atr[i] * 2.0; sl = ep + dist
                units = rsk / dist
                fee = (ep * units) * 0.0006; pos = -1
    tot = w + ls
    wr = round(w / tot * 100, 1) if tot > 0 else 0
    net = round(bal - 50000.0, 2)
    wd = round(min(dpnl.values()), 2) if dpnl else 0
    ok = "PASS" if (net > 0 and mdd < 9.5 and wd > -2400) else "FAIL"
    a = f"TREND 4H {sym} | Tr:{tot} | WR:{wr}%"
    b = f"Net:${net} | DD:{round(mdd,1)}% | {ok}"
    print(a + " | " + b)

print("=== TEAM 1: BOUNCE / REVERSION (2 YEARS) ===")
coins = ["ETH-USD", "BTC-USD", "BNB-USD",
         "XRP-USD", "ADA-USD", "LTC-USD"]
for s in coins:
    run_rev(s, 1.75, 1.5)
run_rev("BTC-USD", 2.0, 2.0)

print("\n=== TEAM 2: 4-HOUR TREND BREAKOUT (2 YEARS) ===")
for s in ["BTC-USD", "ETH-USD", "SOL-USD", "GC=F"]:
    run_trend(s, get_4h(s))

print("=== ROUND 3 COMPLETE ===")
