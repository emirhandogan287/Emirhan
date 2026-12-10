"""Fiyat verisi: Binance'in herkese açık API'si (anahtar gerekmez)."""
import numpy as np
import pandas as pd
import requests

BINANCE = "https://api.binance.com/api/v3/klines"
INTERVALS = {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w"}


def normalize_symbol(sym: str) -> str:
    sym = sym.upper().replace("/", "").replace("-", "")
    return sym if sym.endswith(("USDT", "TRY", "BTC", "FDUSD", "USDC")) else sym + "USDT"


def fetch_klines(symbol: str, interval: str = "4h", limit: int = 1000) -> pd.DataFrame:
    if interval not in INTERVALS:
        raise ValueError(f"Geçersiz zaman dilimi: {interval}. Seçenekler: {sorted(INTERVALS)}")
    r = requests.get(BINANCE, params={"symbol": normalize_symbol(symbol), "interval": interval, "limit": limit}, timeout=15)
    if r.status_code != 200:
        raise RuntimeError(f"{symbol}: Binance hatası {r.status_code} – {r.text[:150]}")
    raw = r.json()
    df = pd.DataFrame(raw, columns=["time", "open", "high", "low", "close", "volume", "ct", "qv", "n", "tb", "tq", "i"])
    df = df[["time", "open", "high", "low", "close", "volume"]].astype(float)
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    return df.set_index("time")


def demo_klines(seed: int = 0, n: int = 500) -> pd.DataFrame:
    """İnternet olmadan denemek için rastgele (sahte) fiyat serisi."""
    rng = np.random.default_rng(seed)
    ret = rng.normal(0.0005, 0.02, n) + 0.01 * np.sin(np.arange(n) / 40)
    close = 100 * np.exp(np.cumsum(ret))
    open_ = np.r_[close[0], close[:-1]]
    spread = np.abs(rng.normal(0, 0.01, n)) * close
    df = pd.DataFrame({
        "open": open_, "close": close,
        "high": np.maximum(open_, close) + spread,
        "low": np.minimum(open_, close) - spread,
        "volume": rng.lognormal(10, 0.4, n),
    }, index=pd.date_range("2026-01-01", periods=n, freq="4h"))
    return df
