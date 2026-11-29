import yfinance as yf
import pandas as pd

def get_4h(sym):
    df = yf.Ticker(sym).history(period="730d", interval="1h")
    a = {'Open':'first','High':'max','Low':'min','Close':'last'}
    return df.resample("4h").agg(a).dropna()

def sim_rev(sym):
    df = yf.Ticker(sym).history(period="730d", interval="1h")
    c = df['Close'].values
    h = df['High'].values
    l = df['Low'].values
    dts = df.index.date
    m = df['Close'].rolling(20).mean().values
    s = df['Close'].rolling(20).std().values
    pos, sl, tp, fee, rsk, tr = 0, 0.0, 0.0, 0.0, 100.0, 0
    dpnl = {}
    for i in range(22, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            if l[i] <= sl:
                dpnl[d] += (-rsk - fee); tr += 1; pos = 0
            elif h[i] >= tp:
                dpnl[d] += ((rsk * 1.5) - fee); tr += 1; pos = 0
        elif pos == -1:
            if h[i] >= sl:
                dpnl[d] += (-rsk - fee); tr += 1; pos = 0
            elif l[i] <= tp:
                dpnl[d] += ((rsk * 1.5) - fee); tr += 1; pos = 0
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
    return pd.Series(dpnl), tr

def sim_tr(sym, fp=0.0006):
    df = get_4h(sym)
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
    pos, ep, sl, u, fee, rsk, tr = 0, 0.0, 0.0, 0.0, 0.0, 100.0, 0
    dpnl = {}
    for i in range(55, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            ex_p = max(sl, lo10[i])
            if l[i] <= ex_p:
                dpnl[d] += ((ex_p-ep)*u - fee); tr += 1; pos = 0
        elif pos == -1:
            ex_p = min(sl, hi10[i])
            if h[i] >= ex_p:
                dpnl[d] += ((ep-ex_p)*u - fee); tr += 1; pos = 0
        if pos == 0 and atr[i] > 0:
            if c[i] > hi20[i] and c[i] > ema[i]:
                ep = c[i]; dist = atr[i] * 2.0; sl = ep - dist
                u = rsk / dist; fee = (ep * u) * fp; pos = 1
            elif c[i] < lo20[i] and c[i] < ema[i]:
                ep = c[i]; dist = atr[i] * 2.0; sl = ep + dist
                u = rsk / dist; fee = (ep * u) * fp; pos = -1
    return pd.Series(dpnl), tr

def audit(name, slist, mults):
    p, tr_t = pd.Series(dtype=float), 0
    for s, t in slist:
        p = p.add(s, fill_value=0.0)
        tr_t += t
    p = p.sort_index()
    print(f"\n=== {name} ({round(tr_t/24,1)}/mo) ===")
    for m in mults:
        dp = p * m
        eq = 50000.0 + dp.cumsum()
        dd = round(((eq.cummax()-eq)/eq.cummax()*100).max(), 1)
        net = round(eq.iloc[-1] - 50000.0, 0)
        mo = round(net / 24.0, 0)
        wd = round(dp.min(), 0)
        ok = "FTMO SAFE" if (dd < 8.0 and wd > -2000) else "RISKY"
        print(f"${int(100*m)}/tr | Net:${net} (${mo}/mo) | DD:{dd}% | WD:${wd} | {ok}")

r_eth = sim_rev("ETH-USD")
t_eth = sim_tr("ETH-USD", 0.0006)
t_btc = sim_tr("BTC-USD", 0.0006)
t_sol = sim_tr("SOL-USD", 0.0006)
t_xrp = sim_tr("XRP-USD", 0.0006)
t_ada = sim_tr("ADA-USD", 0.0006)
t_dog = sim_tr("DOGE-USD", 0.0006)
t_gc  = sim_tr("GC=F", 0.0003)
t_si  = sim_tr("SI=F", 0.0003)
t_cl  = sim_tr("CL=F", 0.0003)

m1 = [r_eth, t_eth, t_btc, t_gc, t_si]
audit("MIX 1: ELITE 5 (ETH1H+ETH4H+BTC+GOLD+SILVER)", m1, [0.75, 1.0, 1.25])

m2 = [r_eth, t_eth, t_btc, t_gc, t_si, t_cl]
audit("MIX 2: ELITE 6 (+ OIL)", m2, [0.75, 1.0, 1.25])

m3 = [r_eth, t_eth, t_btc, t_sol, t_xrp,
      t_ada, t_dog, t_gc, t_si, t_cl]
audit("MIX 3: ALL 10 (SMART SIZING)", m3, [0.5, 0.65, 0.8])

print("\n=== ROUND 5 COMPLETE ===")
