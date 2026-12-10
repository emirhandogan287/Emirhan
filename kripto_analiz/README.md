# Kripto Analiz Sistemi

Coinlerin yükseliş ve düşüşlerini 8 farklı teknik indikatörle takip eden, her coine
**-100 ile +100 arasında bir puan** veren ve **AL / SAT sinyalleri** üreten komut satırı aracı. Veriler Binance'in herkese açık API'sinden çekilir; API anahtarı gerekmez.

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
python main.py BTC ETH SOL --izle 15    # 15 dakikada bir yeniler, yeni AL/SAT sinyalinde uyarır
python main.py BTC ETH --sinyaller 10   # her coinin son 10 sinyali ve her birinin sonucu
python main.py BTC ETH SOL --backtest -i 1d   # stratejiyi geçmiş veride dener
python main.py --demo                   # internet olmadan sahte veriyle dener
```

Zaman dilimleri: `1m 5m 15m 30m 1h 2h 4h 6h 12h 1d 1w`

## AL / SAT sinyalleri nasıl oluşur?

1. Her mum kapandığında 8 indikatör puanlanır ve toplanır.
2. Puan **+20 veya üstüne** çıkınca → **AL sinyali** (yükseliş beklentisi).
3. Puan **-20 veya altına** inince → **SAT sinyali** (düşüş beklentisi, varsa pozisyondan çık).
4. Aynı yönde art arda sinyal verilmez: AL'dan sonraki sinyal her zaman SAT'tır (ve tersi).
5. Sinyaller sadece **kapanmış mumlardan** hesaplanır, yani verildikten sonra değişmez.

Yeni bir sinyal oluşunca ekranda şöyle bir kart çıkar ve sinyal `sinyaller.csv` dosyasına kaydedilir:

```
╔══════════ 🔔 AL SİNYALİ: BTCUSDT ══════════
║ YÜKSELİŞ beklentisi – alım
║ Mum kapanışı : 10.12.2026 08:00
║ Giriş fiyatı : …   (puan +35)
║ Stop-loss    : …   (-4.1%)
║ Hedef        : …   (+6.2%)
╚══════════════════════════════════════════
```

Tablodaki **SON SİNYAL** sütunu her coinin en son sinyalini, kaç mum önce verildiğini ve o andan bu yana
yüzde kaç kazandırdığını veya kaybettirdiğini gösterir. Sürekli takip için `--izle` kullan ve pencereyi açık bırak.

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

**Durum:** ≥50 GÜÇLÜ AL · ≥20 AL · -20 ile 20 arası NÖTR · ≤-20 SAT · ≤-50 GÜÇLÜ SAT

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
