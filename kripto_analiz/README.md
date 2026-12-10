# Kripto Analiz Sistemi

Coinlerin yükseliş ve düşüşlerini 8 farklı teknik indikatörle takip eden, her coine
**-100 ile +100 arasında bir puan** veren ve sonucu **GÜÇLÜ AL / AL / NÖTR / SAT / GÜÇLÜ SAT** diye
özetleyen komut satırı aracı. Veriler Binance'in herkese açık API'sinden çekilir; API anahtarı gerekmez.

## Kurulum

```bash
cd kripto_analiz
pip install -r requirements.txt
```

## Kullanım

```bash
python main.py                          # popüler 8 coin, 4 saatlik grafik
python main.py BTC ETH SOL PEPE         # istediğin coinler
python main.py BTC -i 1h --detay        # 1 saatlik grafik, puanın nedenleriyle birlikte
python main.py BTC ETH --izle 15        # 15 dakikada bir yeniler, karar değişince uyarır
python main.py BTC ETH SOL --backtest -i 1d --limit 1000   # stratejiyi geçmiş veride dener
python main.py --demo                   # internet olmadan sahte veriyle dener
```

Zaman dilimleri: `1m 5m 15m 30m 1h 2h 4h 6h 12h 1d 1w`

## Kullanılan indikatörler ve puanları

| İndikatör | Neye bakar | Puan |
|---|---|---|
| EMA 20 / 50 / 200 | Trendin yönü (fiyat EMA200'ün üstünde mi, EMA20 EMA50'yi geçti mi) | ±25 |
| MACD (12,26,9) | Momentum ve kesişimler | ±15 |
| RSI (14) | Aşırı alım (>70) ve aşırı satım (<30) | ±15 |
| Stochastic RSI | Kısa vadeli dip ve tepe dönüşleri | ±10 |
| Bollinger Bantları (20,2) | Fiyat bantların dışına taştı mı | ±10 |
| ADX (14) | Trendin gücü (25'in üstü güçlü, 20'nin altı yatay) | ±10 |
| OBV | Hacimle para girişi veya çıkışı | ±10 |
| Hacim oranı | Ortalamanın 1,5 katını geçen hacim patlamaları | ±5 |

**Karar:** ≥50 GÜÇLÜ AL · ≥20 AL · -20 ile 20 arası NÖTR · ≤-20 SAT · ≤-50 GÜÇLÜ SAT

**Stop / Hedef:** ATR (ortalama gerçek aralık) ile hesaplanır. Stop 2×ATR, hedef 3×ATR uzaklıktadır.

## Dosyalar

- `indicators.py`: indikatör hesapları
- `signals.py`: puanlama, karar ve backtest
- `data.py`: Binance'ten veri çekme ve demo verisi
- `main.py`: komut satırı arayüzü

Puanları değiştirmek için `signals.py` içindeki `puanla` fonksiyonunu düzenlemen yeterli.

> ⚠ Bu araç yatırım tavsiyesi değildir. İndikatörler geçmiş fiyatlara bakar ve geleceği garanti etmez.
> Gerçek para koymadan önce `--backtest` ile denemen önerilir.
> Bazı ülkelerde Binance API'sine erişim kısıtlıysa VPN gerekebilir.
