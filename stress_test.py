import yfinance as yf
import pandas as pd

RSK = 150.0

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
    pos, sl, tp, fee, dpnl = 0, 0.0, 0.0, 0.0, {}
    for i in range(22, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            if l[i] <= sl:
                dpnl[d] += (-RSK - fee); pos = 0
            elif h[i] >= tp:
                dpnl[d] += ((RSK * 1.5) - fee); pos = 0
        elif pos == -1:
            if h[i] >= sl:
                dpnl[d] += (-RSK - fee); pos = 0
            elif l[i] <= tp:
                dpnl[d] += ((RSK * 1.5) - fee); pos = 0
        if pos == 0 and s[i] > 0 and s[i-1] > 0:
            z, pz = (c[i]-m[i])/s[i], (c[i-1]-m[i-1])/s[i-1]
            if pz < -1.75 and z >= -1.75 and c[i] < m[i]:
                dist = c[i] - (m[i] - s[i] * 3.0)
                if dist > 0:
                    sl, tp = c[i]-dist, c[i]+(dist*1.5)
                    fee = (c[i]*(RSK/dist))*0.0006; pos = 1
            elif pz > 1.75 and z <= 1.75 and c[i] > m[i]:
                dist = (m[i] + s[i] * 3.0) - c[i]
                if dist > 0:
                    sl, tp = c[i]+dist, c[i]-(dist*1.5)
                    fee = (c[i]*(RSK/dist))*0.0006; pos = -1
    return pd.Series(dpnl)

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
    pos, ep, sl, u, fee, dpnl = 0, 0.0, 0.0, 0.0, 0.0, {}
    for i in range(55, len(c)):
        d = dts[i]
        dpnl[d] = dpnl.get(d, 0.0)
        if pos == 1:
            ex_p = max(sl, lo10[i])
            if l[i] <= ex_p:
                dpnl[d] += ((ex_p-ep)*u - fee); pos = 0
        elif pos == -1:
            ex_p = min(sl, hi10[i])
            if h[i] >= ex_p:
                dpnl[d] += ((ep-ex_p)*u - fee); pos = 0
        if pos == 0 and atr[i] > 0:
            if c[i] > hi20[i] and c[i] > ema[i]:
                ep = c[i]; dist = atr[i] * 2.0; sl = ep - dist
                u = RSK / dist; fee = (ep * u) * fp; pos = 1
            elif c[i] < lo20[i] and c[i] < ema[i]:
                ep = c[i]; dist = atr[i] * 2.0; sl = ep + dist
                u = RSK / dist; fee = (ep * u) * fp; pos = -1
    return pd.Series(dpnl)

engines = [
    sim_rev("ETH-USD"),
    sim_tr("ETH-USD", 0.0006),
    sim_tr("BTC-USD", 0.0006),
    sim_tr("GC=F", 0.0003),
    sim_tr("SI=F", 0.0003),
    sim_tr("CL=F", 0.0003)
]

p = pd.Series(dtype=float)
for s in engines:
    p = p.add(s, fill_value=0.0)
p = p.sort_index()
p.index = pd.to_datetime(p.index)

eq = 50000.0 + p.cumsum()
dd = round(((eq.cummax() - eq) / eq.cummax() * 100).max(), 1)
net = round(eq.iloc[-1] - 50000.0, 0)
wd = round(p.min(), 0)

monthly = p.groupby(p.index.to_period("M")).sum()
wins_m = int((monthly > 0).sum())
loss_m = int((monthly <= 0).sum())
avg_m = round(net / len(monthly), 0)

print("=== MIX 2: 24-MONTH SCORECARD ($150/TRADE) ===")
for dt, val in monthly.items():
    tag = "WIN " if val > 0 else "LOSS"
    print(f"{dt} | {tag} | ${round(val, 2)}")

print("\n=== FINAL 2-YEAR AUDIT ($150 RISK / 0.30%) ===")
print(f"Green Months: {wins_m} | Red Months: {loss_m}")
print(f"2-Year Total Net: ${net}")
print(f"Monthly Average:  ${avg_m}/mo")
print(f"Best Month:  ${round(monthly.max(), 0)}")
print(f"Worst Month: ${round(monthly.min(), 0)}")
print(f"Max Drawdown: {dd}% | Worst Day: ${wd}")
ok = "FTMO SAFE" if (dd < 8.5 and wd > -2000) else "RISKY"
print(f"FTMO VERDICT: {ok}")
print("=== SCORECARD COMPLETE ===")
