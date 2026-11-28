"""Türkçe komutları internet gerektirmeden eylemlere çeviren kural tabanlı ayrıştırıcı.

Anlayamadığı cümlelerde None döner; o zaman (açıksa) yapay zekâ devreye girer.
"""

from __future__ import annotations

import re

from .actions import UYGULAMALAR

# Uygulamaların söylenebilecek farklı adları
UYGULAMA_ADLARI = {
    "youtube": ["youtube", "yutup", "yutub", "yutüp"],
    "netflix": ["netflix", "netfliks"],
    "spotify": ["spotify", "spotifay", "müzik"],
    "disney": ["disney", "disney plus", "dizni"],
    "prime": ["prime", "prime video", "amazon"],
    "kodi": ["kodi"],
    "plex": ["plex"],
    "ayarlar": ["ayarlar", "ayarları"],
    "chrome": ["chrome", "tarayıcı", "krom"],
}

SAYI_KELIMELERI = {
    "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7,
    "sekiz": 8, "dokuz": 9, "on": 10, "yirmi": 20, "otuz": 30, "kırk": 40,
    "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90, "yüz": 100,
}


def normallestir(metin: str) -> str:
    # Türkçe büyük/küçük harf: "I" -> "ı", "İ" -> "i"
    metin = metin.replace("I", "ı").replace("İ", "i").lower()
    metin = metin.replace("’", "'").replace("`", "'")
    metin = re.sub(r"[^\w\s']", " ", metin)
    return re.sub(r"\s+", " ", metin).strip()


def _sayi_bul(metin: str) -> int | None:
    rakam = re.search(r"\d+", metin)
    if rakam:
        return int(rakam.group())
    toplam, bulundu = 0, False
    for kelime in metin.split():
        if kelime in SAYI_KELIMELERI:
            toplam += SAYI_KELIMELERI[kelime]
            bulundu = True
    return toplam if bulundu else None


def _uygulama_bul(metin: str) -> str | None:
    for anahtar, adlar in UYGULAMA_ADLARI.items():
        for ad in sorted(adlar, key=len, reverse=True):
            if re.search(rf"\b{re.escape(ad)}", metin):
                return anahtar
    return None


def _tus(ad: str, tekrar: int = 1) -> dict:
    return {"eylem": "tus", "tus": ad, "tekrar": tekrar}


def _var(metin: str, *kokler: str) -> bool:
    return any(re.search(rf"\b{k}", metin) for k in kokler)


def ayristir(ham_metin: str) -> list[dict] | None:
    m = normallestir(ham_metin)
    if not m:
        return None

    # --- YouTube'da arama: "youtube'da tarkan aç", "youtubeda maç özetleri ara"
    yt = re.search(r"\b(?:youtube|yutup|yutub)'?\s?(?:da|de|ta|te)\s+(.+)", m)
    if yt:
        sorgu = re.sub(r"\s+(?:aç|ara|oynat|bul|göster|izle|başlat)$", "", yt.group(1)).strip()
        if sorgu:
            return [{"eylem": "youtube_ara", "sorgu": sorgu}]

    # --- Ses
    if _var(m, "ses", "volüm"):
        if _var(m, "sessiz", "kapat") and not _var(m, "aç"):
            return [_tus("sessiz")]
        seviye = _sayi_bul(m)
        if seviye is not None and _var(m, "yap", "ayarla", "getir", "seviye", "olsun"):
            return [{"eylem": "ses_ayarla", "seviye": max(0, min(100, seviye))}]
        adim = min(seviye or 3, 20)
        if _var(m, "kıs", "azalt", "düşür", "alçalt"):
            return [_tus("ses_azalt", adim)]
        if _var(m, "aç", "artır", "arttır", "yükselt", "fazla"):
            return [_tus("ses_artir", adim)]
    if _var(m, "sessize al", "sesi kes", "sustur"):
        return [_tus("sessiz")]

    # --- Uygulama açma: "netflix'i aç", "youtube aç"
    uygulama = _uygulama_bul(m)
    if uygulama and _var(m, "aç", "başlat", "gir", "git", "çalıştır"):
        return [{"eylem": "uygulama_ac", "uygulama": uygulama}]

    # --- Güç
    if _var(m, "tv", "televizyon", "ekran"):
        if _var(m, "kapat", "uyut", "söndür"):
            return [_tus("uyut")]
        if _var(m, "aç", "uyandır"):
            return [_tus("uyandir")]

    # --- Oynatma
    if _var(m, "duraklat", "durdur", "dur", "bekle", "pause"):
        return [_tus("oynat_duraklat")]
    if _var(m, "devam", "oynat", "başlat", "play"):
        return [_tus("oynat_duraklat")]
    if _var(m, "sonraki", "ileri", "atla"):
        return [_tus("sonraki")]
    if _var(m, "önceki"):
        return [_tus("onceki")]

    # --- Kanal
    if _var(m, "kanal"):
        if _var(m, "aşağı", "geri", "önceki"):
            return [_tus("kanal_asagi")]
        return [_tus("kanal_yukari")]

    # --- Gezinme
    if _var(m, "ana ekran", "ana sayfa", "anasayfa", "menü"):
        return [_tus("ana_ekran")]
    if _var(m, "geri"):
        return [_tus("geri")]
    tekrar = min(_sayi_bul(m) or 1, 20)
    for kok, tus in (("yukarı", "yukari"), ("aşağı", "asagi"), ("sol", "sol"), ("sağ", "sag")):
        if _var(m, kok):
            return [_tus(tus, tekrar)]
    if _var(m, "tamam", "seç", "onayla", "ok"):
        return [_tus("tamam")]

    # --- Yazı yazma: "yaz merhaba dünya"
    yaz = re.match(r"^yaz\s+(.+)", m)
    if yaz:
        return [{"eylem": "yazi_yaz", "metin": yaz.group(1)}]

    return None


assert set(UYGULAMA_ADLARI) <= set(UYGULAMALAR)
