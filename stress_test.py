import yfinance as yf
import pandas as pd

def get_4h(sym):
    df = yf.Ticker(sym).history(period="730d", interval="1h")
    if df is None or len(df) < 100:
        return None
    a = {'Open':'first','High':'max','Low':'min','Close':'last'}
    return df.resample("4h").agg(a).dropna()

def sim_rev(sym):
    df = yf.Ticker(sym).history(period="730d", interval="1h")
    if df is None or len(df) < 100:
        return None, 0
    c = df['Close'].values
    h = df['High'].values
    l = df['Low'].values
    dts = df.index.date
    m = df['Close'].rolling(20).mean().values
    s = df['Close'].rolling(20).std().values
    bal, pk, mdd, w, ls = 50000.0, 50000.0, 0.0, 0, 0
    pos, sl, tp, fee, rsk, dpnl = 0, 0.0, 0.0, 0.0, 125.0, {}
    for i in range(22, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            if l[i] <= sl:
                p = -rsk - fee; bal += p; dpnl[d] += p
                ls += 1; pos = 0
            elif h[i] >= tp:
                p = (rsk * 1.5) - fee; bal += p; dpnl[d] += p
                w += 1; pos = 0
        elif pos == -1:
            if h[i] >= sl:
                p = -rsk - fee; bal += p; dpnl[d] += p
                ls += 1; pos = 0
            elif l[i] <= tp:
                p = (rsk * 1.5) - fee; bal += p; dpnl[d] += p
                w += 1; pos = 0
        pk = max(pk, bal)
        mdd = max(mdd, (pk - bal) / pk * 100.0)
        if pos == 0 and s[i] > 0 and s[i-1] > 0:
            z, pz = (c[i]-m[i])/s[i], (c[i-1]-m[i-1])/s[i-1]
            if pz < -1.75 and z >= -1.75 and c[i] < m[i]:
                dist = c[i] - (m[i] - s[i] * 3.0)
                if dist > 0:
                    sl, tp = c[i]-dist, c[i]+(dist*1.5)
                    fee = (c[i]*(rsk/dist))*0.0006; pos = 1
            elif pz > 1.75 and z <= 1.75 and c[i] > m[i]:
                dist = (m[i] + s[i] * 3.0) - c[i]
                if dist > 0:
                    sl, tp = c[i]+dist, c[i]-(dist*1.5)
                    fee = (c[i]*(rsk/dist))*0.0006; pos = -1
    tot = w + ls
    net = round(bal - 50000.0, 2)
    ok = net > 0 and mdd < 9.5
    st = "PASS" if ok else "FAIL"
    print(f"REV {sym} | Tr:{tot} | Net:${net} | DD:{round(mdd,1)}% | {st}")
    return (pd.Series(dpnl) if ok else None), (tot if ok else 0)

def sim_tr(sym, fp=0.0006):
    df = get_4h(sym)
    if df is None or len(df) < 100:
        return None, 0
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
    pos, ep, sl, u, fee, rsk, dpnl = 0, 0.0, 0.0, 0.0, 0.0, 125.0, {}
    for i in range(55, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            ex_p = max(sl, lo10[i])
            if l[i] <= ex_p:
                p = (ex_p - ep) * u - fee; bal += p; dpnl[d] += p
                if p > 0: w += 1
                else: ls += 1
                pos = 0
        elif pos == -1:
            ex_p = min(sl, hi10[i])
            if h[i] >= ex_p:
                p = (ep - ex_p) * u - fee; bal += p; dpnl[d] += p
                if p > 0: w += 1
                else: ls += 1
                pos = 0
        pk = max(pk, bal)
        mdd = max(mdd, (pk - bal) / pk * 100.0)
        if pos == 0 and atr[i] > 0:
            if c[i] > hi20[i] and c[i] > ema[i]:
                ep = c[i]; dist = atr[i] * 2.0; sl = ep - dist
                u = rsk / dist; fee = (ep * u) * fp; pos = 1
            elif c[i] < lo20[i] and c[i] < ema[i]:
                ep = c[i]; dist = atr[i] * 2.0; sl = ep + dist
                u = rsk / dist; fee = (ep * u) * fp; pos = -1
    tot = w + ls
    net = round(bal - 50000.0, 2)
    ok = net > 0 and mdd < 9.5
    st = "PASS" if ok else "FAIL"
    print(f"TR4H {sym} | Tr:{tot} | Net:${net} | DD:{round(mdd,1)}% | {st}")
    return (pd.Series(dpnl) if ok else None), (tot if ok else 0)

port = pd.Series(dtype=float)
tr_sum = 0

print("=== TESTING ALL ASSETS (2 FULL YEARS) ===")
s, tr = sim_rev("ETH-USD")
if s is not None:
    port = port.add(s, fill_value=0.0)
    tr_sum += tr

c_list = ["BTC-USD", "ETH-USD", "SOL-USD",
          "XRP-USD", "ADA-USD", "DOGE-USD"]
for sym in c_list:
    s, tr = sim_tr(sym, 0.0006)
    if s is not None:
        port = port.add(s, fill_value=0.0)
        tr_sum += tr

m_list = ["GC=F", "SI=F", "NQ=F", "ES=F", "CL=F"]
for sym in m_list:
    s, tr = sim_tr(sym, 0.0003)
    if s is not None:
        port = port.add(s, fill_value=0.0)
        tr_sum += tr

port = port.sort_index()
print("\n=== COMBINED $50K PORTFOLIO (ALL WINNERS TOGETHER) ===")
lvls = [(1.0, "$125"), (1.6, "$200"), (2.0, "$250")]
for mult, r_lbl in lvls:
    dp = port * mult
    eq = 50000.0 + dp.cumsum()
    dd = round(((eq.cummax() - eq) / eq.cummax() * 100.0).max(), 1)
    net = round(eq.iloc[-1] - 50000.0, 2)
    mo = round(net / 24.0, 0)
    wd = round(dp.min(), 0)
    ok = "FTMO SAFE" if (dd < 9.0 and wd > -2300) else "TOO RISKY"
    print(f"Risk {r_lbl} | Net:${net} (${mo}/mo) | DD:{dd}% | WD:${wd} | {ok}")

print(f"Total Winning Trades: {tr_sum} ({round(tr_sum/24,1)}/mo)")
print("=== ROUND 4 COMPLETE ===")
