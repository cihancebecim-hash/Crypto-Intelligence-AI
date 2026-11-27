import streamlit as st
import requests
import pandas as pd
import numpy as np

st.set_page_config(page_title="Crypto Intelligence AI",layout="wide")
st.title("Crypto Intelligence AI Cloud")
st.caption("Araştırma prototipi • Gerçek emir iletimi yok")
coin=st.selectbox("Varlık",["BTC","ETH","SOL","BNB","LINK","AVAX"])
@st.cache_data(ttl=60)
def candles(coin):
    r=requests.get("https://data-api.binance.vision/api/v3/klines",params={"symbol":coin+"USDT","interval":"1h","limit":1000},timeout=15)
    r.raise_for_status()
    d=pd.DataFrame(r.json()).iloc[:,[0,1,4,6]]
    d.columns=["time","open","close","end"]
    d=d.astype(float)
    d=d[d.end<pd.Timestamp.now(tz="UTC").timestamp()*1000]
    if len(d)<150 or not np.isfinite(d.values).all() or (d[["open","close"]]<=0).any().any() or not d.time.is_monotonic_increasing or d.time.duplicated().any():
        raise ValueError("Geçersiz veri")
    return d
try:
    d=candles(coin)
except Exception as e:
    st.error("Piyasa verisi alınamadı: "+str(e))
    st.stop()
c=d.close
d["EMA20"]=c.ewm(span=20,adjust=False).mean()
d["EMA50"]=c.ewm(span=50,adjust=False).mean()
st.metric("Son kapanış (USDT)",f"{c.iloc[-1]:,.4f}")
st.metric("Saatlik volatilite",f"{np.log(c).diff().std()*100:.2f}%")
st.line_chart(d.set_index(pd.to_datetime(d.time,unit="ms"))[["close","EMA20","EMA50"]])
st.subheader("Geçmiş strateji testi")
fee=st.number_input("Tek yön maliyet (%)",0.0,5.0,0.15)/100
cash=10000.; units=0.; peak=cash; locked=False; curve=[]; dd=0.
for i in range(100,len(d)):
    o=d.open.iloc[i]; close=c.iloc[i]
    signal=d.EMA20.iloc[i-1]>d.EMA50.iloc[i-1]
    eq=cash+units*o
    if 1-eq/peak>=.15: locked=True
    if units and (not signal or locked):
        cash+=units*o*(1-fee); units=0.
    elif not units and signal and not locked:
        amount=min(cash,eq*.05); cash-=amount; units=amount*(1-fee)/o
    eq=cash+units*close; peak=max(peak,eq); dd=max(dd,1-eq/peak)
    if dd>=.15: locked=True
    curve.append(eq)
st.metric("Test getirisi",f"{(curve[-1]/10000-1)*100:.2f}%")
st.metric("Kapanış bazlı azami düşüş",f"{dd*100:.2f}%")
st.line_chart(curve)
st.warning("EMA referans stratejisidir; eğitilmiş tahmin modeli değildir. Test sonuçları gelecekteki getiriyi garanti etmez.")
