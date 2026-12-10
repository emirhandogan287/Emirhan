#!/usr/bin/env python3
"""Kripto Analiz Sistemi – komut satırı.

Örnekler:
  python main.py BTC ETH SOL                 # 4 saatlik grafikte analiz
  python main.py BTC -i 1h --detay           # 1 saatlik, tüm nedenlerle
  python main.py BTC ETH --izle 15           # 15 dakikada bir yenile, yeni AL/SAT sinyalinde uyar
  python main.py BTC --sinyaller 10          # son 10 AL/SAT sinyalini ve sonuçlarını listele
  python main.py BTC ETH --backtest -i 1d    # stratejiyi geçmiş veride dene
  python main.py --demo                      # internet olmadan sahte veriyle dene
"""
import argparse
import csv
import os
import time
from datetime import datetime

from data import demo_klines, fetch_klines, normalize_symbol
from indicators import add_all
from signals import analiz_et, backtest, sinyalleri_bul

VARSAYILAN = ["BTC", "ETH", "BNB", "SOL", "XRP", "AVAX", "DOGE", "ADA"]
BAR_SAAT = {"1m": 1 / 60, "5m": 5 / 60, "15m": 0.25, "30m": 0.5, "1h": 1, "2h": 2, "4h": 4,
            "6h": 6, "12h": 12, "1d": 24, "1w": 168}
RENK = {"GÜÇLÜ AL": "\033[1;92m", "AL": "\033[92m", "NÖTR": "\033[93m", "SAT": "\033[91m", "GÜÇLÜ SAT": "\033[1;91m"}
SIFIRLA = "\033[0m"


def veri(sembol, args, i):
    return demo_klines(seed=i) if args.demo else fetch_klines(sembol, args.interval, args.limit)


def fmt(x):
    return f"{x:,.2f}" if x >= 1 else f"{x:.6f}"


def sinyal_kisa(sg, interval):
    if not sg:
        return "-"
    renk = RENK[sg.tip]
    return f"{renk}{sg.tip}{SIFIRLA} {sg.kac_mum_once} mum önce @ {fmt(sg.fiyat)} ({sg.getiri:+.1f}%)"


def tablo(sonuclar, detay, interval):
    print(f"\n{'COIN':<10}{'FİYAT':>14}{'24s %':>9}{'RSI':>6}{'PUAN':>6}  {'DURUM':<10}  SON SİNYAL")
    print("-" * 100)
    for a in sorted(sonuclar, key=lambda a: -a.puan):
        renk = RENK[a.karar]
        print(f"{a.sembol:<10}{fmt(a.fiyat):>14}{a.degisim_24:>+8.2f}%{a.rsi:>6.0f}{a.puan:>+6}  "
              f"{renk}{a.karar:<10}{SIFIRLA}  {sinyal_kisa(a.son_sinyal, interval)}")
    if detay:
        for a in sonuclar:
            print(f"\n▶ {a.sembol} – {a.karar} ({a.puan:+}) | ADX {a.adx:.0f}")
            for n in a.nedenler:
                print("   •", n)
    print("\nPuan -100…+100. Puan +20'yi yukarı geçince AL, -20'yi aşağı geçince SAT sinyali oluşur.")
    print("Sinyaller sadece KAPANMIŞ mumlardan hesaplanır; parantezdeki %, sinyalden bu yana sonuçtur.")
    print("⚠ Bu bir yatırım tavsiyesi değildir; indikatörler geçmiş fiyata bakar, geleceği garanti etmez.")


def sinyal_karti(sg):
    renk = RENK[sg.tip]
    yon = "YÜKSELİŞ beklentisi – alım" if sg.tip == "AL" else "DÜŞÜŞ beklentisi – satış / çıkış"
    print(f"\a\n{renk}╔══════════ 🔔 {sg.tip} SİNYALİ: {sg.sembol} ══════════{SIFIRLA}")
    print(f"{renk}║{SIFIRLA} {yon}")
    print(f"{renk}║{SIFIRLA} Mum kapanışı : {sg.zaman:%d.%m.%Y %H:%M}")
    print(f"{renk}║{SIFIRLA} Giriş fiyatı : {fmt(sg.fiyat)}   (puan {sg.puan:+})")
    print(f"{renk}║{SIFIRLA} Stop-loss    : {fmt(sg.stop)}   ({(sg.stop / sg.fiyat - 1) * 100:+.1f}%)")
    print(f"{renk}║{SIFIRLA} Hedef        : {fmt(sg.hedef)}   ({(sg.hedef / sg.fiyat - 1) * 100:+.1f}%)")
    print(f"{renk}╚══════════════════════════════════════════{SIFIRLA}")


def kaydet(sg, interval, dosya="sinyaller.csv"):
    yeni = not os.path.exists(dosya)
    with open(dosya, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if yeni:
            w.writerow(["kayit_zamani", "coin", "zaman_dilimi", "sinyal", "mum_zamani", "fiyat", "puan", "stop", "hedef"])
        w.writerow([f"{datetime.now():%Y-%m-%d %H:%M}", sg.sembol, interval, sg.tip, f"{sg.zaman:%Y-%m-%d %H:%M}",
                    round(sg.fiyat, 8), sg.puan, round(sg.stop, 8), round(sg.hedef, 8)])


def sinyal_listesi(args):
    for i, s in enumerate(args.coinler):
        try:
            df = veri(s, args, i)
            sym = normalize_symbol(s) if not args.demo else f"DEMO{i}"
            canli = df["close"].iloc[-1]
            sinyaller = sinyalleri_bul(sym, add_all(df.iloc[:-1]))[-args.sinyaller:]
        except Exception as e:
            print(f"✗ {s}: {e}")
            continue
        print(f"\n▶ {sym} – son {len(sinyaller)} sinyal ({args.interval}) | şu anki fiyat {fmt(canli)}")
        print(f"  {'TARİH':<17}{'SİNYAL':<8}{'FİYAT':>14}{'STOP':>14}{'HEDEF':>14}{'SONRAKİ SİNYALE KADAR':>24}")
        for j, sg in enumerate(sinyaller):
            bitis = sinyaller[j + 1].fiyat if j + 1 < len(sinyaller) else canli
            yon = 1 if sg.tip == "AL" else -1
            sonuc = yon * (bitis / sg.fiyat - 1) * 100
            etiket = "(hâlâ açık)" if j + 1 == len(sinyaller) else ""
            print(f"  {sg.zaman:%d.%m.%Y %H:%M}  {RENK[sg.tip]}{sg.tip:<8}{SIFIRLA}{fmt(sg.fiyat):>14}"
                  f"{fmt(sg.stop):>14}{fmt(sg.hedef):>14}{sonuc:>+16.2f}% {etiket}")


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
    ap.add_argument("--limit", type=int, default=1000, help="Kaç mum çekilsin (en fazla 1000, en az 250)")
    ap.add_argument("--detay", action="store_true", help="Her coin için puanın nedenlerini yaz")
    ap.add_argument("--izle", type=float, metavar="DAKİKA", help="Belirtilen aralıkla sürekli takip et")
    ap.add_argument("--sinyaller", type=int, metavar="N", help="Her coin için son N AL/SAT sinyalini listele")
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

    if args.sinyaller:
        sinyal_listesi(args)
        return

    goruldu = {}  # coin -> son bildirilen sinyalin mum zamanı
    ilk = True
    while True:
        print(f"\n=== {datetime.now():%d.%m.%Y %H:%M} | zaman dilimi: {args.interval} ===")
        sonuclar = tara(args)
        tablo(sonuclar, args.detay, args.interval)
        for a in sonuclar:
            sg = a.son_sinyal
            if not sg:
                continue
            yeni = goruldu.get(a.sembol) != sg.zaman
            # İlk taramada sadece son kapanan mumda oluşan (taze) sinyalleri göster
            if yeni and (not ilk or sg.kac_mum_once == 0):
                sinyal_karti(sg)
                kaydet(sg, args.interval)
            goruldu[a.sembol] = sg.zaman
        ilk = False
        if not args.izle:
            break
        time.sleep(args.izle * 60)


if __name__ == "__main__":
    main()
