import yfinance as yf, pandas as pd
import urllib.request as u, json, os

URL = "https://ntfy.sh/cozie-btc-alerts"
SF = "state.json"
st = json.load(open(SF)) if os.path.exists(SF) else {}

def go(m):
    print("ALERT:", m)
    u.urlopen(URL, m.encode())

def lot(d, cs):
    if d <= 0:
        return 0.01
    return max(0.01, round(125.0 / (d * cs), 2))

# 1. ETH 1H BOUNCE
df = yf.Ticker("ETH-USD").history(period="10d", interval="1h")
if df is not None and len(df) > 25:
    c = df['Close']
    m, s = c.rolling(20).mean(), c.rolling(20).std()
    k = "ETH_1H"
    cur = st.get(k, {"p": 0, "sl": 0, "tp": 0})
    px = round(float(c.iloc[-2]), 2)
    hi, lo = float(df['High'].iloc[-2]), float(df['Low'].iloc[-2])
    if cur["p"] == 1 and (lo <= cur["sl"] or hi >= cur["tp"]):
        go(f"CLOSE [ETHUSD 1H]: Exit Long @ ~{px}")
        cur = {"p": 0, "sl": 0, "tp": 0}
    elif cur["p"] == -1 and (hi >= cur["sl"] or lo <= cur["tp"]):
        go(f"CLOSE [ETHUSD 1H]: Exit Short @ ~{px}")
        cur = {"p": 0, "sl": 0, "tp": 0}
    s2, s3 = float(s.iloc[-2]), float(s.iloc[-3])
    if cur["p"] == 0 and s2 > 0 and s3 > 0:
        mv = float(m.iloc[-2])
        z = (px - mv) / s2
        pz = (float(c.iloc[-3]) - float(m.iloc[-3])) / s3
        if pz < -1.75 and z >= -1.75 and px < mv:
            d = px - (mv - s2 * 3.0)
            if d > 0:
                sl, tp = round(px - d, 2), round(px + d * 1.5, 2)
                cur = {"p": 1, "sl": sl, "tp": tp}
                t = f"MIX2 [ETHUSD 1H]: BUY @ {px} | LOT:{lot(d,10)}"
                go(t + f" | SL:{sl} | TP:{tp}")
        elif pz > 1.75 and z <= 1.75 and px > mv:
            d = (mv + s2 * 3.0) - px
            if d > 0:
                sl, tp = round(px + d, 2), round(px - d * 1.5, 2)
                cur = {"p": -1, "sl": sl, "tp": tp}
                t = f"MIX2 [ETHUSD 1H]: SELL @ {px} | LOT:{lot(d,10)}"
                go(t + f" | SL:{sl} | TP:{tp}")
    st[k] = cur
    print(f"{k} | Px:{px} | Pos:{cur['p']}")

# 2. 4H TREND (ETH, BTC, GOLD, SILVER, OIL)
cfg = [("ETH-USD","ETHUSD",10,2), ("BTC-USD","BTCUSD",1,2),
       ("GC=F","XAUUSD",100,2), ("SI=F","XAGUSD",5000,3),
       ("CL=F","USOIL.cash",100,3)]
agg = {'Open':'first','High':'max','Low':'min','Close':'last'}
for ys, fs, cs, dg in cfg:
    r = yf.Ticker(ys).history(period="30d", interval="1h")
    if r is None or len(r) < 100:
        continue
    d4 = r.resample("4h").agg(agg).dropna()
    if len(d4) < 60:
        continue
    c, h, l = d4['Close'], d4['High'], d4['Low']
    atr = (h - l).rolling(14).mean()
    ema = c.ewm(span=50).mean()
    h20 = h.rolling(20).max().shift(1)
    l20 = l.rolling(20).min().shift(1)
    h10 = h.rolling(10).max().shift(1)
    l10 = l.rolling(10).min().shift(1)
    k = f"TR4H_{fs}"
    cur = st.get(k, {"p": 0, "sl": 0, "d": 0})
    px = round(float(c.iloc[-2]), dg)
    bh, bl = float(h.iloc[-2]), float(l.iloc[-2])
    if cur["p"] == 1:
        ex = max(cur["sl"], round(float(l10.iloc[-2]), dg))
        if bl <= ex:
            go(f"CLOSE [{fs} 4H]: Trend ended! Exit Long.")
            cur = {"p": 0, "sl": 0, "d": 0}
        elif ex > cur["sl"] + cur["d"] * 0.2:
            cur["sl"] = ex
            go(f"TRAIL [{fs} 4H]: Move Long SL to {ex}")
    elif cur["p"] == -1:
        ex = min(cur["sl"], round(float(h10.iloc[-2]), dg))
        if bh >= ex:
            go(f"CLOSE [{fs} 4H]: Trend ended! Exit Short.")
            cur = {"p": 0, "sl": 0, "d": 0}
        elif ex < cur["sl"] - cur["d"] * 0.2:
            cur["sl"] = ex
            go(f"TRAIL [{fs} 4H]: Move Short SL to {ex}")
    if cur["p"] == 0 and float(atr.iloc[-2]) > 0:
        d = round(float(atr.iloc[-2]) * 2.0, dg)
        if px > float(h20.iloc[-2]) and px > float(ema.iloc[-2]):
            sl = round(px - d, dg)
            cur = {"p": 1, "sl": sl, "d": d}
            t = f"MIX2 [{fs} 4H]: BUY @ {px} | LOT:{lot(d,cs)}"
            go(t + f" | SL:{sl} (-{d}) | TP:TRAIL")
        elif px < float(l20.iloc[-2]) and px < float(ema.iloc[-2]):
            sl = round(px + d, dg)
            cur = {"p": -1, "sl": sl, "d": d}
            t = f"MIX2 [{fs} 4H]: SELL @ {px} | LOT:{lot(d,cs)}"
            go(t + f" | SL:{sl} (+{d}) | TP:TRAIL")
    st[k] = cur
    print(f"{k} | Px:{px} | Pos:{cur['p']}")

json.dump(st, open(SF, "w"), indent=2)
print("=== MIX 2 COMPLETE ===")
