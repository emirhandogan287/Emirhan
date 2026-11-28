"""ADB (Android Debug Bridge) üzerinden TV ile konuşan katman."""

from __future__ import annotations

import os
import shutil
import subprocess


class AdbHatasi(RuntimeError):
    pass


class TV:
    def __init__(self, adres: str | None = None, deneme: bool | None = None):
        # TV_IP ör. "192.168.1.50" veya "192.168.1.50:5555"
        adres = adres or os.environ.get("TV_IP", "")
        if adres and ":" not in adres:
            adres += ":5555"
        self.adres = adres
        # DENEME_MODU=1 ise komutlar TV'ye gönderilmez, sadece döndürülür.
        if deneme is None:
            deneme = os.environ.get("DENEME_MODU", "0") == "1"
        self.deneme = deneme or not adres

    def _adb(self, *argumanlar: str, zaman_asimi: int = 10) -> str:
        if not shutil.which("adb"):
            raise AdbHatasi("Bilgisayarda 'adb' bulunamadı. Kurulum için README'ye bakın.")
        try:
            sonuc = subprocess.run(
                ["adb", "-s", self.adres, *argumanlar],
                capture_output=True,
                text=True,
                timeout=zaman_asimi,
            )
        except subprocess.TimeoutExpired:
            raise AdbHatasi("TV yanıt vermedi (zaman aşımı).")
        if sonuc.returncode != 0:
            raise AdbHatasi((sonuc.stderr or sonuc.stdout).strip() or "ADB hatası")
        return sonuc.stdout.strip()

    def baglan(self) -> str:
        if self.deneme:
            return "Deneme modu: TV'ye bağlanılmadı."
        if not shutil.which("adb"):
            raise AdbHatasi("Bilgisayarda 'adb' bulunamadı. Kurulum için README'ye bakın.")
        sonuc = subprocess.run(
            ["adb", "connect", self.adres], capture_output=True, text=True, timeout=10
        )
        cikti = (sonuc.stdout + sonuc.stderr).strip()
        if "connected" not in cikti:
            raise AdbHatasi(cikti or "TV'ye bağlanılamadı.")
        return cikti

    def calistir(self, komutlar: list[str]) -> list[str]:
        if self.deneme:
            return [f"[deneme] {k}" for k in komutlar]
        self.baglan()
        return [self._adb("shell", k) for k in komutlar]
