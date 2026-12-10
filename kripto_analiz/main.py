#!/usr/bin/env python3
"""Kripto Analiz Sistemi – komut satırı.

Örnekler:
  python main.py BTC ETH SOL                 # 4 saatlik grafikte analiz
  python main.py BTC -i 1h --detay           # 1 saatlik, tüm nedenlerle
  python main.py BTC ETH --izle 15           # 15 dakikada bir yenile, karar değişince uyar
  python main.py BTC ETH --backtest -i 1d    # stratejiyi geçmiş veride dene
  python main.py --demo                      # internet olmadan sahte veriyle dene
"""
import argparse
import time
from datetime import datetime

from data import demo_klines, fetch_klines, normalize_symbol
from signals import analiz_et, backtest

VARSAYILAN = ["BTC", "ETH", "BNB", "SOL", "XRP", "AVAX", "DOGE", "ADA"]
BAR_SAAT = {"1m": 1 / 60, "5m": 5 / 60, "15m": 0.25, "30m": 0.5, "1h": 1, "2h": 2, "4h": 4,
            "6h": 6, "12h": 12, "1d": 24, "1w": 168}
RENK = {"GÜÇLÜ AL": "\033[1;92m", "AL": "\033[92m", "NÖTR": "\033[93m", "SAT": "\033[91m", "GÜÇLÜ SAT": "\033[1;91m"}
SIFIRLA = "\033[0m"


def veri(sembol, args, i):
    return demo_klines(seed=i) if args.demo else fetch_klines(sembol, args.interval, args.limit)


def fmt(x):
    return f"{x:,.2f}" if x >= 1 else f"{x:.6f}"


def tablo(sonuclar, detay):
    print(f"\n{'COIN':<10}{'FİYAT':>14}{'24s %':>9}{'RSI':>6}{'ADX':>6}{'PUAN':>6}  {'KARAR':<10}{'STOP':>14}{'HEDEF':>14}")
    print("-" * 99)
    for a in sorted(sonuclar, key=lambda a: -a.puan):
        renk = RENK[a.karar]
        print(f"{a.sembol:<10}{fmt(a.fiyat):>14}{a.degisim_24:>+8.2f}%{a.rsi:>6.0f}{a.adx:>6.0f}{a.puan:>+6}  "
              f"{renk}{a.karar:<10}{SIFIRLA}{fmt(a.stop):>14}{fmt(a.hedef):>14}")
    if detay:
        for a in sonuclar:
            print(f"\n▶ {a.sembol} – {a.karar} ({a.puan:+})")
            for n in a.nedenler:
                print("   •", n)
    print("\nPuan: -100 (çok zayıf) … +100 (çok güçlü). Stop = 2×ATR, Hedef = 3×ATR.")
    print("⚠ Bu bir yatırım tavsiyesi değildir; indikatörler geçmiş fiyata bakar, geleceği garanti etmez.")


def tara(args):
    sonuclar = []
    bar_24 = max(1, round(24 / BAR_SAAT[args.interval]))
    for i, s in enumerate(args.coinler):
        try:
            sonuclar.append(analiz_et(normalize_symbol(s) if not args.demo else f"DEMO{i}", veri(s, args, i), bar_24))
        except Exception as e:
            print(f"✗ {s}: {e}")
    return sonuclar


def main():
    ap = argparse.ArgumentParser(description="Kripto teknik analiz sistemi")
    ap.add_argument("coinler", nargs="*", default=VARSAYILAN, help="Örn: BTC ETH SOL (varsayılan: popüler 8 coin)")
    ap.add_argument("-i", "--interval", default="4h", help="Zaman dilimi: 15m, 1h, 4h, 1d … (varsayılan 4h)")
    ap.add_argument("--limit", type=int, default=500, help="Kaç mum çekilsin (EMA200 için en az 250)")
    ap.add_argument("--detay", action="store_true", help="Her coin için puanın nedenlerini yaz")
    ap.add_argument("--izle", type=float, metavar="DAKİKA", help="Belirtilen aralıkla sürekli takip et")
    ap.add_argument("--backtest", action="store_true", help="Stratejiyi geçmiş veride test et")
    ap.add_argument("--demo", action="store_true", help="İnternetsiz, sahte veriyle çalıştır")
    args = ap.parse_args()
    if args.interval not in BAR_SAAT:
        ap.error(f"Geçersiz zaman dilimi. Seçenekler: {', '.join(BAR_SAAT)}")
    if args.demo and args.coinler == VARSAYILAN:
        args.coinler = ["A", "B", "C"]

    if args.backtest:
        print(f"\nBacktest ({args.interval}, {args.limit} mum, giriş puanı ≥ 20, %0.1 komisyon)")
        for i, s in enumerate(args.coinler):
            try:
                r = backtest(veri(s, args, i))
                print(f"{s:<8} strateji {r['strateji_getiri_%']:>+8.1f}%   al-tut {r['al_tut_getiri_%']:>+8.1f}%   "
                      f"{r['islem_sayisi']} işlem, kazanma %{r['kazanma_orani_%']:.0f}")
            except Exception as e:
                print(f"✗ {s}: {e}")
        return

    onceki = {}
    while True:
        print(f"\n=== {datetime.now():%d.%m.%Y %H:%M} | zaman dilimi: {args.interval} ===")
        sonuclar = tara(args)
        tablo(sonuclar, args.detay)
        for a in sonuclar:
            if a.sembol in onceki and onceki[a.sembol] != a.karar:
                print(f"\a🔔 UYARI: {a.sembol} kararı değişti: {onceki[a.sembol]} → {a.karar}")
            onceki[a.sembol] = a.karar
        if not args.izle:
            break
        time.sleep(args.izle * 60)


if __name__ == "__main__":
    main()
