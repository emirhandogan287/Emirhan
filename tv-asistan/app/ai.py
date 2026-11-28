"""Kural tabanlı ayrıştırıcının anlamadığı serbest cümleler için Claude desteği.

ANTHROPIC_API_KEY tanımlı değilse bu modül devre dışı kalır.
Claude yalnızca şemaya uyan eylem listesi döndürebilir; doğrudan komut
çalıştıramaz. Her eylem ayrıca actions.adb_komutlari içinde doğrulanır.
"""

from __future__ import annotations

import json
import os

from .actions import TUSLAR, UYGULAMALAR

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")

SISTEM = f"""Sen bir Android TV'yi kontrol eden Türkçe ev asistanısın.
Kullanıcının isteğini aşağıdaki eylemlerden oluşan bir listeye çevir.

Eylemler:
- tus: bir kumanda tuşuna bas. "tus" alanı şunlardan biri: {", ".join(TUSLAR)}.
  "tekrar" kaç kez basılacağı (1-20).
- ses_ayarla: sesi belirli bir seviyeye getir. "seviye" 0-100.
- uygulama_ac: uygulama aç. "uygulama" şunlardan biri: {", ".join(UYGULAMALAR)}.
- youtube_ara: YouTube'da arama yap ve sonuçları aç. "sorgu" arama metni.
- yazi_yaz: ekrandaki kutuya yazı yaz. "metin" yazılacak yazı.

Kurallar:
- Kullanılmayan alanları boş bırak: tekrar=1, seviye=0, diğer metinler "".
- İstek TV ile ilgili değilse veya yapılamıyorsa eylem listesini boş bırak ve
  "yanit" alanında nedenini kısaca söyle.
- Öneri istenirse (ör. "ne izlesek") uygun bir YouTube araması seç.
- "yanit" alanında kullanıcıya ne yaptığını tek kısa Türkçe cümleyle söyle."""

SEMA = {
    "type": "object",
    "properties": {
        "eylemler": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "eylem": {
                        "type": "string",
                        "enum": ["tus", "ses_ayarla", "uygulama_ac", "youtube_ara", "yazi_yaz"],
                    },
                    "tus": {"type": "string"},
                    "tekrar": {"type": "integer"},
                    "seviye": {"type": "integer"},
                    "uygulama": {"type": "string"},
                    "sorgu": {"type": "string"},
                    "metin": {"type": "string"},
                },
                "required": ["eylem", "tus", "tekrar", "seviye", "uygulama", "sorgu", "metin"],
                "additionalProperties": False,
            },
        },
        "yanit": {"type": "string"},
    },
    "required": ["eylemler", "yanit"],
    "additionalProperties": False,
}

# Her eylem için gerçekten kullanılan alanlar
ALANLAR = {
    "tus": ("tus", "tekrar"),
    "ses_ayarla": ("seviye",),
    "uygulama_ac": ("uygulama",),
    "youtube_ara": ("sorgu",),
    "yazi_yaz": ("metin",),
}


def etkin() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def _temizle(eylem: dict) -> dict:
    ad = eylem.get("eylem")
    return {"eylem": ad, **{k: eylem.get(k) for k in ALANLAR.get(ad, ())}}


def yorumla(metin: str) -> tuple[list[dict], str]:
    """Serbest cümleyi (eylemler, yanıt) çiftine çevirir."""
    import anthropic

    istemci = anthropic.Anthropic()
    try:
        cevap = istemci.beta.messages.create(
            model=MODEL,
            max_tokens=2000,
            system=SISTEM,
            messages=[{"role": "user", "content": metin}],
            output_config={
                "effort": "low",  # basit görev: hızlı yanıt için düşük efor
                "format": {"type": "json_schema", "schema": SEMA},
            },
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError:
        return [], "Claude API anahtarı geçersiz."
    except anthropic.RateLimitError:
        return [], "Claude şu an yoğun, biraz sonra tekrar deneyin."
    except anthropic.APIConnectionError:
        return [], "Claude'a bağlanılamadı; internet bağlantısını kontrol edin."
    except anthropic.APIStatusError as hata:
        return [], f"Claude hatası ({hata.status_code})."

    if cevap.stop_reason == "refusal":
        return [], "Bu isteği yerine getiremiyorum."
    if cevap.stop_reason == "max_tokens":
        return [], "Yanıt yarıda kesildi, isteği kısaltıp tekrar deneyin."

    metin_blogu = next((b.text for b in cevap.content if b.type == "text"), None)
    if not metin_blogu:
        return [], "Claude'dan yanıt alınamadı."
    try:
        veri = json.loads(metin_blogu)
    except json.JSONDecodeError:
        return [], "Claude'un yanıtı okunamadı."
    return [_temizle(e) for e in veri.get("eylemler", [])], veri.get("yanit", "")
