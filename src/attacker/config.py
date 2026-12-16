"""
config.py — Ortam değişkenlerini ve ajan ayarlarını yükler.

API anahtarı ASLA koda yazılmaz; .env dosyasından okunur.
.env dosyası .gitignore ile git'e girmez (bkz. README güvenlik notu).
"""

import os
from dataclasses import dataclass

# .env dosyasını okumak için küçük yardımcı.
# python-dotenv kuruluysa onu kullanır; değilse dosyayı elle okur
# (tek bir bağımlılığa takılmamak ve kodu sade tutmak için).
def _env_dosyasini_yukle(dosya=".env"):
    if not os.path.exists(dosya):
        return
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(dosya)
        return
    except Exception:
        pass
    # Yedek: satır satır KEY=VALUE oku
    with open(dosya, "r", encoding="utf-8") as f:
        for satir in f:
            satir = satir.strip()
            if not satir or satir.startswith("#") or "=" not in satir:
                continue
            anahtar, deger = satir.split("=", 1)
            os.environ.setdefault(anahtar.strip(), deger.strip())


@dataclass
class Ayarlar:
    """Ajanın tüm çalışma ayarları tek yerde."""

    # --- LLM (Gemini) ---
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-lite-latest"

    # --- Hedef ---
    # VM bağlantısı henüz kurulmadı. Bağlantı gelince buraya kurbanın IP'si verilir.
    hedef_ip: str = ""

    # --- Çalışma modu ---
    # stub=True iken hiçbir gerçek araç çalıştırılmaz; sahte/örnek çıktı döner.
    # Böylece VM olmadan da ajanın MANTIĞI uçtan uca test edilebilir.
    stub_mod: bool = True

    # --- Döngü ---
    maks_adim: int = 10          # ReAct döngüsü en fazla kaç tur dönsün
    komut_zaman_asimi: int = 120  # Her shell komutu için saniye

    # --- Metasploit RPC (opsiyonel, Gün 4'te kullanılır) ---
    msf_rpc_host: str = "127.0.0.1"
    msf_rpc_port: int = 55553
    msf_rpc_parola: str = ""

    # --- Log ---
    log_dizini: str = "logs"


def ayarlari_oku() -> Ayarlar:
    """.env'i yükler ve Ayarlar nesnesini doldurur."""
    _env_dosyasini_yukle()

    def _bool(deger, varsayilan):
        if deger is None:
            return varsayilan
        return deger.strip().lower() in ("1", "true", "yes", "evet", "on")

    return Ayarlar(
        gemini_api_key=os.environ.get("GEMINI_API_KEY", ""),
        gemini_model=os.environ.get("GEMINI_MODEL", "gemini-flash-lite-latest"),
        hedef_ip=os.environ.get("HEDEF_IP", ""),
        stub_mod=_bool(os.environ.get("STUB_MOD"), True),
        maks_adim=int(os.environ.get("MAKS_ADIM", "10")),
        komut_zaman_asimi=int(os.environ.get("KOMUT_ZAMAN_ASIMI", "120")),
        msf_rpc_host=os.environ.get("MSF_RPC_HOST", "127.0.0.1"),
        msf_rpc_port=int(os.environ.get("MSF_RPC_PORT", "55553")),
        msf_rpc_parola=os.environ.get("MSF_RPC_PAROLA", ""),
        log_dizini=os.environ.get("LOG_DIZINI", "logs"),
    )
