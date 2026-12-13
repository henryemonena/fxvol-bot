import time, os, requests
import pandas as pd
import numpy as np

TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT = "-1005685708393"

SYMS = {
 "FX Vol 20": "FXVOL20",
 "FX Vol 40": "FXVOL40",
 "FX Vol 60": "FXVOL60",
 "FX Vol 80": "FXVOL80",
 "FX Vol 99": "FXVOL99",
}

def send(t):
    u = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        requests.post(u, data={"chat_id": CHAT, "text": t, "parse_mode": "HTML"}, timeout=15)
    except:
        pass

def get(sym, tf, n=200):
    try:
        from tvDatafeed import TvDatafeed, Interval
        tv = TvDatafeed()
        it = Interval.in_1_hour if tf == "60" else Interval.in_4_hour
        df = tv.get_hist(symbol=sym, exchange="OANDA", interval=it, n_bars=n)
        if df is None: return None
        df = df.reset_index()
        df.columns = [c.lower() for c in df.columns]
        return df
    except:
        return None
   
def ind(df):
    df['ema50'] = df['close'].ewm(span=50).mean()
    df['tr'] = np.maximum(df['high']-df['low'], np.maximum(abs(df['high']-df['close'].shift(1)), abs(df['low']-df['close'].shift(1))))
    df['atr'] = df['tr'].rolling(14).mean()
    return df
 def trend(sym):
    df = get(sym, "240", 100)
    if df is None: return "NEUTRAL"
    df = ind(df)
    l = df.iloc[-1]
    if l['close'] > l['ema50']: return "UP"
    if l['close'] < l['ema50']: return "DOWN"
    return "NEUTRAL"

def bull(df):
    p, c = df.iloc[-2], df.iloc[-1]
    return c['close']>c['open'] and p['close']<p['open'] and c['close']>p['open'] and c['open']<p['close']

def bear(df):
    p, c = df.iloc[-2], df.iloc[-1]
    return c['close']<c['open'] and p['close']>p['open'] and c['close']<p['open'] and c['open']>p['close']

def check(name, sym):
    t4 = trend(sym)
    df = get(sym, "60", 200)
    if df is None: return
    df = ind(df)
    l = df.iloc[-1]
    atr, e = l['atr'], l['close']
    if pd.isna(atr) or atr == 0: return
    res = df.iloc[-30:]['high'].max()
    sup = df.iloc[-30:]['low'].min()
    up = any(df['close'].iloc[-6:-1] > res*0.999)
    dn = any(df['close'].iloc[-6:-1] < sup*1.001)
    if t4 == "UP" and up and bull(df) and abs(e-res)/res < 0.005:
        sl, tp1, tp2 = e-atr, e+atr, e+2*atr
        send(f"<b>🟢 FXVOL - {name}</b>\n\n<b>BUY</b> Break+Retest+Engulfing\n4H: UP\n\n<b>Entry:</b> {e:.2f}\n<b>SL:</b> {sl:.2f} (1x ATR)\n<b>TP1:</b> {tp1:.2f} (1x ATR)\n<b>TP2:</b> {tp2:.2f} (2x ATR)\n\nATR: {atr:.2f}")
        return
    if t4 == "DOWN" and dn and bear(df) and abs(e-sup)/sup < 0.005:
        sl, tp1, tp2 = e+atr, e-atr, e-2*atr
        send(f"<b>🔴 FXVOL - {name}</b>\n\n<b>SELL</b> Break+Retest+Engulfing\n4H: DOWN\n\n<b>Entry:</b> {e:.2f}\n<b>SL:</b> {sl:.2f} (1x ATR)\n<b>TP1:</b> {tp1:.2f} (1x ATR)\n<b>TP2:</b> {tp2:.2f} (2x ATR)\n\nATR: {atr:.2f}")

print("FXVOL Bot Started")
while True:
    for n, s in SYMS.items():
        try: check(n, s)
        except: pass
    time.sleep(15*60)
