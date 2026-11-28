"""Ev TV Asistanı - web sunucusu.

Çalıştırma:  uvicorn app.main:app --host 0.0.0.0 --port 8000
Telefondan:  http://<bilgisayarın-ip-adresi>:8000
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import ai
from .actions import UYGULAMALAR, GecersizEylem, adb_komutlari
from .adb import TV, AdbHatasi
from .parser import ayristir

STATIK = Path(__file__).resolve().parent.parent / "static"
PIN = os.environ.get("ASISTAN_PIN", "")

app = FastAPI(title="Ev TV Asistanı")
tv = TV()


def pin_kontrol(x_asistan_pin: str = Header(default="")):
    if PIN and not secrets.compare_digest(x_asistan_pin, PIN):
        raise HTTPException(status_code=401, detail="PIN hatalı")


class Komut(BaseModel):
    metin: str = Field(min_length=1, max_length=300)


class Eylem(BaseModel):
    eylem: dict


def _uygula(eylemler: list[dict]) -> list[str]:
    # Önce hepsini doğrula, sonra çalıştır: yarım iş kalmasın.
    komutlar = [k for e in eylemler for k in adb_komutlari(e)]
    return tv.calistir(komutlar)


@app.get("/")
def ana_sayfa():
    return FileResponse(STATIK / "index.html")


@app.get("/api/durum")
def durum():
    return {
        "tv": tv.adres or None,
        "deneme_modu": tv.deneme,
        "yapay_zeka": ai.etkin(),
        "pin_gerekli": bool(PIN),
        "uygulamalar": list(UYGULAMALAR),
    }


@app.post("/api/komut", dependencies=[Depends(pin_kontrol)])
def komut(istek: Komut):
    eylemler = ayristir(istek.metin)
    kaynak, yanit = "kural", ""
    if eylemler is None:
        if not ai.etkin():
            return {
                "basarili": False,
                "yanit": "Bu komutu anlayamadım. (Serbest cümleler için yapay zekâyı açın.)",
                "eylemler": [],
            }
        eylemler, yanit = ai.yorumla(istek.metin)
        kaynak = "yapay_zeka"
        if not eylemler:
            return {"basarili": False, "yanit": yanit or "Yapılacak bir şey bulunamadı.", "eylemler": []}
    try:
        cikti = _uygula(eylemler)
    except GecersizEylem as hata:
        return {"basarili": False, "yanit": f"Geçersiz eylem: {hata}", "eylemler": eylemler}
    except AdbHatasi as hata:
        return {"basarili": False, "yanit": f"TV hatası: {hata}", "eylemler": eylemler}
    return {
        "basarili": True,
        "yanit": yanit or "Tamam.",
        "kaynak": kaynak,
        "eylemler": eylemler,
        "cikti": cikti,
    }


@app.post("/api/eylem", dependencies=[Depends(pin_kontrol)])
def eylem(istek: Eylem):
    try:
        cikti = _uygula([istek.eylem])
    except GecersizEylem as hata:
        raise HTTPException(status_code=400, detail=str(hata))
    except AdbHatasi as hata:
        raise HTTPException(status_code=502, detail=str(hata))
    return {"basarili": True, "cikti": cikti}


app.mount("/static", StaticFiles(directory=STATIK), name="static")
