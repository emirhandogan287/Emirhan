# 📺 Ev TV Asistanı

Telefondan sesle veya yazıyla Android TV'nizi yöneten, Türkçe konuşan kişisel asistan.

```
Telefon (tarayıcı)  ──Wi-Fi──▶  Bilgisayar / Raspberry Pi  ──ADB──▶  Android TV
  "sesi 20 yap"                 (bu sunucu)                     sesi 20 yapar
```

## Neler yapabilir?

| Örnek komut | Ne olur |
|---|---|
| TV'yi aç / TV'yi kapat | TV uyanır / uyku moduna geçer |
| sesi 20 yap · sesi kıs · sesi 5 artır · sessize al | Ses kontrolü |
| Netflix'i aç · YouTube aç · Spotify aç | Uygulamayı başlatır |
| YouTube'da maç özetleri aç | YouTube'da arama yapar |
| duraklat · devam · sonraki | Oynatma kontrolü |
| geri · ana ekran · 3 kez aşağı · tamam | Kumanda gibi gezinme |
| yaz merhaba | Ekrandaki arama kutusuna yazı yazar |
| *"bu akşam ailece ne izlesek"* | **Yapay zekâ açıksa** serbest cümleleri anlar |

Ayrıca ekranda tam bir kumanda ve uygulama kısayolları da vardır.

## Kurulum

### 1. TV'de ADB'yi açın (bir kez)
1. **Ayarlar → Cihaz Tercihleri → Hakkında** menüsünde **Yapı (Build)** satırına 7 kez basın → "Artık geliştiricisiniz".
2. **Ayarlar → Cihaz Tercihleri → Geliştirici seçenekleri** → **USB hata ayıklama** ve (varsa) **Ağ üzerinden hata ayıklama / ADB** seçeneğini açın.
3. TV'nin IP adresini not edin: **Ayarlar → Ağ ve İnternet → (bağlı ağ)**. Ör. `192.168.1.50`
4. Modemden TV'ye **sabit IP** vermeniz önerilir (IP değişmesin).

### 2. Bilgisayara ADB ve Python kurun
- **Windows:** [Platform Tools](https://developer.android.com/tools/releases/platform-tools)'u indirin, klasörü PATH'e ekleyin.
- **Linux / Raspberry Pi:** `sudo apt install adb python3-venv`
- **macOS:** `brew install android-platform-tools`

Python 3.10 veya üzeri gerekir.

### 3. Asistanı kurun ve çalıştırın
```bash
cd tv-asistan
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export TV_IP=192.168.1.50          # Windows: set TV_IP=192.168.1.50
adb connect $TV_IP                 # İlk seferde TV ekranında "İzin ver" deyin (Her zaman izin ver'i işaretleyin)

uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 4. Telefondan açın
Telefon aynı Wi-Fi'de olmalı. Tarayıcıda `http://<bilgisayarın-ip-adresi>:8000` adresine gidin.
Chrome menüsünden **"Ana ekrana ekle"** derseniz uygulama gibi açılır.

## Ayarlar (ortam değişkenleri)

| Değişken | Açıklama |
|---|---|
| `TV_IP` | TV'nin IP adresi. Boşsa **deneme modu**: komutlar TV'ye gönderilmez, sadece gösterilir. |
| `DENEME_MODU=1` | TV_IP tanımlı olsa bile deneme modunda çalışır. |
| `ASISTAN_PIN` | Ayarlanırsa telefonda bu PIN girilmeden komut çalışmaz (evdeki misafirler için). |
| `ANTHROPIC_API_KEY` | Yapay zekâyı açar (aşağıya bakın). |
| `CLAUDE_MODEL` | Kullanılacak model (varsayılan `claude-opus-5-5`). |

## Yapay zekâ (isteğe bağlı)

Basit komutlar internetsiz, kural tabanlı olarak anlaşılır ve ücretsizdir.
Anlaşılmayan cümleler için **Claude** devreye girebilir:

```bash
export ANTHROPIC_API_KEY=sk-ant-...   # https://console.anthropic.com adresinden alınır
```

- Her serbest cümle bir API çağrısıdır ve **ücretlidir** (kısa komutlarda çok düşük).
- Claude doğrudan komut çalıştıramaz; yalnızca izin verilen eylem listesinden seçim yapar
  ve her eylem sunucuda tekrar doğrulanır.

## Mikrofon hakkında

Tarayıcılar mikrofonu yalnızca güvenli adreslerde (HTTPS veya `localhost`) açar.
Ev ağında `http://` kullandığınız için 🎤 butonu çalışmayabilir. Çözümler:

1. **En kolayı:** Metin kutusuna dokunun ve **klavyenin mikrofon tuşuyla** (Gboard 🎤) konuşun, sonra gönderin.
2. Android Chrome'da `chrome://flags/#unsafely-treat-insecure-origin-as-secure` ayarına
   `http://<bilgisayar-ip>:8000` adresini ekleyip etkinleştirin.

## Sorun giderme

- **"unauthorized"**: TV ekranındaki ADB izin penceresini onaylayın.
- **"failed to connect"**: TV açık mı, IP doğru mu, Geliştirici seçeneklerinde ağ hata ayıklaması açık mı?
- **Ses seviyesi değişmiyor**: Bazı TV'lerde ses ölçeği 0-15'tir; `sesi 10 yap` gibi küçük değerler deneyin
  veya "sesi artır / kıs" kullanın.
- **Uygulama açılmıyor**: Paket adı TV'nizde farklı olabilir. `adb shell pm list packages | grep netflix`
  ile bakıp `app/actions.py` içindeki `UYGULAMALAR` listesini güncelleyin.

## Geliştirme

```bash
pytest                 # testler
```

Dosyalar:
- `app/parser.py`: Türkçe komut ayrıştırıcı (yeni komutlar buraya)
- `app/actions.py`: İzin verilen eylemler ve ADB komutları
- `app/ai.py`: Claude ile serbest cümle anlama
- `app/adb.py`: TV bağlantısı
- `app/main.py`: Web sunucusu
- `static/index.html`: Telefon arayüzü

> ⚠️ Sunucuyu yalnızca ev ağınızda çalıştırın; modemden internete açmayın (port yönlendirme yapmayın).
