"""TV'de çalıştırılabilecek eylemlerin tanımı ve ADB komutlarına çevrilmesi.

Her eylem bir sözlüktür: {"eylem": "<ad>", ...parametreler}
Sadece burada tanımlı eylemler çalıştırılabilir (beyaz liste).
"""

from __future__ import annotations

import shlex
from urllib.parse import quote_plus

# Android tuş kodları
TUSLAR = {
    "guc": 26,
    "uyandir": 224,
    "uyut": 223,
    "ses_artir": 24,
    "ses_azalt": 25,
    "sessiz": 164,
    "ana_ekran": 3,
    "geri": 4,
    "yukari": 19,
    "asagi": 20,
    "sol": 21,
    "sag": 22,
    "tamam": 23,
    "oynat_duraklat": 85,
    "sonraki": 87,
    "onceki": 88,
    "kanal_yukari": 166,
    "kanal_asagi": 167,
}

# Bilinen uygulamalar: kısa ad -> Android TV paket adı
UYGULAMALAR = {
    "youtube": "com.google.android.youtube.tv",
    "netflix": "com.netflix.ninja",
    "spotify": "com.spotify.tv.android",
    "disney": "com.disney.disneyplus",
    "prime": "com.amazon.amazonvideo.livingroom",
    "kodi": "org.xbmc.kodi",
    "plex": "com.plexapp.android",
    "ayarlar": "com.android.tv.settings",
    "chrome": "com.android.chrome",
}

EYLEMLER = [
    "tus",            # {"tus": <TUSLAR anahtarı>, "tekrar": 1-20}
    "ses_ayarla",     # {"seviye": 0-100}
    "uygulama_ac",    # {"uygulama": <UYGULAMALAR anahtarı>}
    "youtube_ara",    # {"sorgu": "..."}
    "yazi_yaz",       # {"metin": "..."}
]


class GecersizEylem(ValueError):
    pass


def _tamsayi(deger, alt: int, ust: int, ad: str) -> int:
    try:
        sayi = int(deger)
    except (TypeError, ValueError):
        raise GecersizEylem(f"'{ad}' bir sayı olmalı")
    if not alt <= sayi <= ust:
        raise GecersizEylem(f"'{ad}' {alt}-{ust} arasında olmalı")
    return sayi


def _metin(deger, ad: str, en_uzun: int = 200) -> str:
    if not isinstance(deger, str) or not deger.strip():
        raise GecersizEylem(f"'{ad}' boş olamaz")
    deger = deger.strip()
    if len(deger) > en_uzun:
        raise GecersizEylem(f"'{ad}' en fazla {en_uzun} karakter olabilir")
    return deger


def adb_komutlari(eylem: dict) -> list[str]:
    """Bir eylemi, `adb shell` ile çalıştırılacak kabuk komutlarına çevirir.

    Kullanıcıdan gelen metinler shlex.quote ile kaçışlanır; böylece TV
    üzerinde istenmeyen komut çalıştırılamaz.
    """
    if not isinstance(eylem, dict):
        raise GecersizEylem("Eylem bir sözlük olmalı")
    ad = eylem.get("eylem")

    if ad == "tus":
        tus = eylem.get("tus")
        if tus not in TUSLAR:
            raise GecersizEylem(f"Bilinmeyen tuş: {tus}")
        tekrar = _tamsayi(eylem.get("tekrar", 1), 1, 20, "tekrar")
        return [f"input keyevent {TUSLAR[tus]}"] * tekrar

    if ad == "ses_ayarla":
        seviye = _tamsayi(eylem.get("seviye"), 0, 100, "seviye")
        # Android sürümüne göre biri çalışır; ikincisi yedek.
        return [
            f"cmd media_session volume --stream 3 --set {seviye} "
            f"|| media volume --stream 3 --set {seviye}"
        ]

    if ad == "uygulama_ac":
        uygulama = eylem.get("uygulama")
        if uygulama not in UYGULAMALAR:
            raise GecersizEylem(f"Bilinmeyen uygulama: {uygulama}")
        paket = UYGULAMALAR[uygulama]
        return [f"monkey -p {paket} -c android.intent.category.LEANBACK_LAUNCHER 1"]

    if ad == "youtube_ara":
        sorgu = _metin(eylem.get("sorgu"), "sorgu")
        url = "https://www.youtube.com/results?search_query=" + quote_plus(sorgu)
        return [
            "am start -a android.intent.action.VIEW "
            f"-d {shlex.quote(url)} {UYGULAMALAR['youtube']}"
        ]

    if ad == "yazi_yaz":
        metin = _metin(eylem.get("metin"), "metin")
        # `input text` boşluğu %s olarak bekler
        return [f"input text {shlex.quote(metin.replace(' ', '%s'))}"]

    raise GecersizEylem(f"Bilinmeyen eylem: {ad}")
