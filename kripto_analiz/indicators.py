"""Teknik indikatörler. Hepsi pandas Series/DataFrame ile çalışır."""
import numpy as np
import pandas as pd


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def _wilder(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(alpha=1 / n, adjust=False).mean()


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    d = close.diff()
    gain = _wilder(d.clip(lower=0), n)
    loss = _wilder(-d.clip(upper=0), n)
    rs = gain / loss.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(100)


def macd(close: pd.Series, fast=12, slow=26, signal=9):
    line = ema(close, fast) - ema(close, slow)
    sig = ema(line, signal)
    return line, sig, line - sig


def bollinger(close: pd.Series, n=20, k=2.0):
    mid = sma(close, n)
    std = close.rolling(n).std()
    return mid + k * std, mid, mid - k * std


def stoch_rsi(close: pd.Series, n=14, k=3, d=3):
    r = rsi(close, n)
    lo, hi = r.rolling(n).min(), r.rolling(n).max()
    st = (r - lo) / (hi - lo).replace(0, np.nan) * 100
    k_line = st.rolling(k).mean()
    return k_line, k_line.rolling(d).mean()


def atr(df: pd.DataFrame, n=14) -> pd.Series:
    pc = df["close"].shift()
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return _wilder(tr, n)


def adx(df: pd.DataFrame, n=14):
    up = df["high"].diff()
    down = -df["low"].diff()
    plus_dm = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=df.index)
    a = atr(df, n)
    plus_di = 100 * _wilder(plus_dm, n) / a
    minus_di = 100 * _wilder(minus_dm, n) / a
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return _wilder(dx.fillna(0), n), plus_di, minus_di


def obv(df: pd.DataFrame) -> pd.Series:
    direction = np.sign(df["close"].diff()).fillna(0)
    return (direction * df["volume"]).cumsum()


def add_all(df: pd.DataFrame) -> pd.DataFrame:
    """Tüm indikatörleri DataFrame'e sütun olarak ekler."""
    df = df.copy()
    c = df["close"]
    df["ema20"], df["ema50"], df["ema200"] = ema(c, 20), ema(c, 50), ema(c, 200)
    df["rsi"] = rsi(c)
    df["macd"], df["macd_sig"], df["macd_hist"] = macd(c)
    df["bb_up"], df["bb_mid"], df["bb_low"] = bollinger(c)
    df["stoch_k"], df["stoch_d"] = stoch_rsi(c)
    df["atr"] = atr(df)
    df["adx"], df["plus_di"], df["minus_di"] = adx(df)
    df["obv"] = obv(df)
    df["obv_ema"] = ema(df["obv"], 20)
    df["vol_ratio"] = df["volume"] / sma(df["volume"], 20)
    return df
