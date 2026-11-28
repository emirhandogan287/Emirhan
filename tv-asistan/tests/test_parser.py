import pytest

from app.actions import GecersizEylem, adb_komutlari
from app.parser import ayristir


@pytest.mark.parametrize(
    "cumle, beklenen",
    [
        ("TV'yi aç", [{"eylem": "tus", "tus": "uyandir", "tekrar": 1}]),
        ("Televizyonu kapat", [{"eylem": "tus", "tus": "uyut", "tekrar": 1}]),
        ("sesi 20 yap", [{"eylem": "ses_ayarla", "seviye": 20}]),
        ("sesi otuz yap", [{"eylem": "ses_ayarla", "seviye": 30}]),
        ("sesi kıs", [{"eylem": "tus", "tus": "ses_azalt", "tekrar": 3}]),
        ("sesi 5 artır", [{"eylem": "tus", "tus": "ses_artir", "tekrar": 5}]),
        ("sessize al", [{"eylem": "tus", "tus": "sessiz", "tekrar": 1}]),
        ("Netflix'i aç", [{"eylem": "uygulama_ac", "uygulama": "netflix"}]),
        ("YouTube aç", [{"eylem": "uygulama_ac", "uygulama": "youtube"}]),
        ("YouTube'da maç özetleri aç", [{"eylem": "youtube_ara", "sorgu": "maç özetleri"}]),
        ("youtubeda Tarkan", [{"eylem": "youtube_ara", "sorgu": "tarkan"}]),
        ("duraklat", [{"eylem": "tus", "tus": "oynat_duraklat", "tekrar": 1}]),
        ("geri", [{"eylem": "tus", "tus": "geri", "tekrar": 1}]),
        ("3 kez aşağı", [{"eylem": "tus", "tus": "asagi", "tekrar": 3}]),
        ("ANA EKRAN", [{"eylem": "tus", "tus": "ana_ekran", "tekrar": 1}]),
        ("yaz merhaba dünya", [{"eylem": "yazi_yaz", "metin": "merhaba dünya"}]),
    ],
)
def test_ayristir(cumle, beklenen):
    assert ayristir(cumle) == beklenen


def test_anlasilmayan_cumle():
    assert ayristir("bu akşam ailece ne izlesek") is None


def test_adb_komutlari_kaciş():
    # Kötü niyetli metin TV'de ayrı bir komut olarak çalışmamalı
    komut = adb_komutlari({"eylem": "yazi_yaz", "metin": "a; reboot"})[0]
    assert komut == "input text 'a;%sreboot'"


@pytest.mark.parametrize(
    "eylem",
    [
        {"eylem": "tus", "tus": "yok"},
        {"eylem": "tus", "tus": "geri", "tekrar": 99},
        {"eylem": "ses_ayarla", "seviye": 500},
        {"eylem": "uygulama_ac", "uygulama": "com.kotu.uygulama"},
        {"eylem": "rm -rf"},
    ],
)
def test_gecersiz_eylemler(eylem):
    with pytest.raises(GecersizEylem):
        adb_komutlari(eylem)
