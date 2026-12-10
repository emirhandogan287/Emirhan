"""İndikatörleri birleştirip -100 ile +100 arası bir puan ve Türkçe yorum üretir."""
from dataclasses import dataclass, field

import pandas as pd

from indicators import add_all


@dataclass
class Analiz:
    sembol: str
    fiyat: float
    puan: int
    karar: str
    degisim_24: float
    rsi: float
    adx: float
    stop: float
    hedef: float
    nedenler: list = field(default_factory=list)
    son_sinyal: object = None  # Sinyal veya None


@dataclass
class Sinyal:
    sembol: str
    tip: str          # "AL" veya "SAT"
    zaman: pd.Timestamp
    fiyat: float
    puan: int
    stop: float
    hedef: float
    kac_mum_once: int = 0
    getiri: float = 0.0   # sinyalden bu yana yön doğrultusundaki % kazanç/kayıp


def karar_metni(puan: float) -> str:
    if puan >= 50:
        return "GÜÇLÜ AL"
    if puan >= 20:
        return "AL"
    if puan <= -50:
        return "GÜÇLÜ SAT"
    if puan <= -20:
        return "SAT"
    return "NÖTR"


def puanla(row: pd.Series, prev: pd.Series):
    """Tek bir mum için puan ve nedenleri döndürür. Maksimum mutlak toplam 100."""
    p, n = 0, []
    c = row["close"]

    # 1) Trend – EMA'lar (25 puan)
    if c > row["ema200"]:
        p += 15; n.append("Fiyat EMA200 üzerinde → ana trend yukarı (+15)")
    else:
        p -= 15; n.append("Fiyat EMA200 altında → ana trend aşağı (-15)")
    if row["ema20"] > row["ema50"]:
        p += 10; n.append("EMA20 > EMA50 → kısa vadeli yükseliş (+10)")
    else:
        p -= 10; n.append("EMA20 < EMA50 → kısa vadeli düşüş (-10)")

    # 2) MACD (15 puan)
    if row["macd_hist"] > 0:
        p += 10; n.append("MACD sinyal çizgisinin üstünde (+10)")
    else:
        p -= 10; n.append("MACD sinyal çizgisinin altında (-10)")
    if prev["macd_hist"] <= 0 < row["macd_hist"]:
        p += 5; n.append("MACD yukarı kesişim yaptı (+5)")
    elif prev["macd_hist"] >= 0 > row["macd_hist"]:
        p -= 5; n.append("MACD aşağı kesişim yaptı (-5)")

    # 3) RSI (15 puan)
    r = row["rsi"]
    if r < 30:
        p += 15; n.append(f"RSI {r:.0f} → aşırı satım, tepki yükselişi olası (+15)")
    elif r > 70:
        p -= 15; n.append(f"RSI {r:.0f} → aşırı alım, düzeltme olası (-15)")
    elif r >= 50:
        p += 5; n.append(f"RSI {r:.0f} → alıcılar baskın (+5)")
    else:
        p -= 5; n.append(f"RSI {r:.0f} → satıcılar baskın (-5)")

    # 4) Stochastic RSI (10 puan)
    k, d = row["stoch_k"], row["stoch_d"]
    if k < 20 and k > d:
        p += 10; n.append("Stoch RSI dipten yukarı dönüyor (+10)")
    elif k > 80 and k < d:
        p -= 10; n.append("Stoch RSI tepeden aşağı dönüyor (-10)")

    # 5) Bollinger (10 puan)
    if c < row["bb_low"]:
        p += 10; n.append("Fiyat Bollinger alt bandının altında (+10)")
    elif c > row["bb_up"]:
        p -= 10; n.append("Fiyat Bollinger üst bandının üstünde (-10)")

    # 6) ADX – trend gücü (10 puan)
    if row["adx"] > 25:
        if row["plus_di"] > row["minus_di"]:
            p += 10; n.append(f"ADX {row['adx']:.0f} → güçlü yükseliş trendi (+10)")
        else:
            p -= 10; n.append(f"ADX {row['adx']:.0f} → güçlü düşüş trendi (-10)")
    elif row["adx"] < 20:
        n.append(f"ADX {row['adx']:.0f} → yatay/zayıf piyasa, sinyaller daha az güvenilir")

    # 7) OBV – hacim akışı (10 puan)
    if row["obv"] > row["obv_ema"]:
        p += 10; n.append("OBV yükseliyor → para girişi var (+10)")
    else:
        p -= 10; n.append("OBV düşüyor → para çıkışı var (-10)")

    # 8) Hacim patlaması (5 puan)
    if row["vol_ratio"] > 1.5:
        if c > row["open"]:
            p += 5; n.append(f"Hacim ortalamanın {row['vol_ratio']:.1f} katı, yeşil mum (+5)")
        else:
            p -= 5; n.append(f"Hacim ortalamanın {row['vol_ratio']:.1f} katı, kırmızı mum (-5)")

    return p, n


ESIK = 20  # puan bu seviyeyi geçince sinyal oluşur


def sinyalleri_bul(sembol: str, df: pd.DataFrame, isinma: int = 200, esik: int = ESIK) -> list:
    """Kapanmış mumlarda yön değişimlerini döndürür: puan >= esik olunca AL, <= -esik olunca SAT.
    Aynı yönde art arda sinyal verilmez; AL'dan sonra bir sonraki sinyal mutlaka SAT'tır (ve tersi).
    df indikatörleri içermelidir (add_all)."""
    sinyaller, durum = [], None
    son_fiyat = df["close"].iloc[-1]
    for i in range(max(isinma, 1), len(df)):
        row = df.iloc[i]
        p, _ = puanla(row, df.iloc[i - 1])
        tip = None
        if p >= esik and durum != "AL":
            tip = "AL"
        elif p <= -esik and durum != "SAT":
            tip = "SAT"
        if tip:
            c, a = row["close"], row["atr"]
            yon = 1 if tip == "AL" else -1
            sinyaller.append(Sinyal(
                sembol=sembol, tip=tip, zaman=df.index[i], fiyat=c, puan=p,
                stop=c - yon * 2 * a, hedef=c + yon * 3 * a,
                kac_mum_once=len(df) - 1 - i,
                getiri=yon * (son_fiyat / c - 1) * 100,
            ))
            durum = tip
    return sinyaller


def analiz_et(sembol: str, df: pd.DataFrame, bar_24s: int = 6) -> Analiz:
    """df'nin son satırı henüz kapanmamış (canlı) mum kabul edilir: fiyat oradan,
    puan ve sinyaller ise sadece kapanmış mumlardan hesaplanır (sonradan değişmesinler diye)."""
    canli = df["close"].iloc[-1]
    df = add_all(df.iloc[:-1])
    row, prev = df.iloc[-1], df.iloc[-2]
    p, nedenler = puanla(row, prev)
    c, a = row["close"], row["atr"]
    long_ = p >= 0
    sinyaller = sinyalleri_bul(sembol, df)
    son = sinyaller[-1] if sinyaller else None
    if son:
        yon = 1 if son.tip == "AL" else -1
        son.getiri = yon * (canli / son.fiyat - 1) * 100
    return Analiz(
        sembol=sembol, fiyat=canli, puan=p, karar=karar_metni(p),
        degisim_24=(canli / df["close"].iloc[-bar_24s] - 1) * 100,
        rsi=row["rsi"], adx=row["adx"],
        stop=c - 2 * a if long_ else c + 2 * a,
        hedef=c + 3 * a if long_ else c - 3 * a,
        nedenler=nedenler, son_sinyal=son,
    )


def backtest(df: pd.DataFrame, giris: int = 20, komisyon: float = 0.001, isinma: int = 200):
    """Basit long-only test: puan >= giris ise al, puan < 0 olursa veya 2×ATR stop'a değerse sat."""
    df = add_all(df)
    sermaye, poz, giris_f, stop = 1.0, False, 0.0, 0.0
    islemler = []
    for i in range(max(isinma, 1), len(df)):
        row, prev = df.iloc[i], df.iloc[i - 1]
        p, _ = puanla(row, prev)
        c = row["close"]
        if poz:
            if row["low"] <= stop or p < 0:
                cikis = stop if row["low"] <= stop else c
                getiri = cikis / giris_f * (1 - komisyon) ** 2 - 1
                sermaye *= 1 + getiri
                islemler.append(getiri)
                poz = False
        elif p >= giris:
            poz, giris_f, stop = True, c, c - 2 * row["atr"]
    if poz:
        getiri = df["close"].iloc[-1] / giris_f * (1 - komisyon) ** 2 - 1
        sermaye *= 1 + getiri
        islemler.append(getiri)
    al_tut = df["close"].iloc[-1] / df["close"].iloc[isinma] - 1
    kazanan = sum(1 for g in islemler if g > 0)
    return {
        "strateji_getiri_%": (sermaye - 1) * 100,
        "al_tut_getiri_%": al_tut * 100,
        "islem_sayisi": len(islemler),
        "kazanma_orani_%": kazanan / len(islemler) * 100 if islemler else 0.0,
    }
