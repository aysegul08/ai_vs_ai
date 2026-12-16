"""
main.py — Saldırı ajanını başlatan giriş noktası.

Çalıştırma:
    python -m src.attacker.main
    python -m src.attacker.main --gorev "Hedefteki SMB servisini bul ve sömür"
    python -m src.attacker.main --hedef 192.168.56.20   # gerçek VM IP'si

Güvenlik: bu ajan YALNIZCA izole, yetkili lab ağında çalıştırılmalıdır.
"""

import argparse

from .agent import SaldiriAjani
from .config import ayarlari_oku


def main():
    ayrac = argparse.ArgumentParser(description="AI vs AI — Saldırı ajanı (Kali)")
    ayrac.add_argument("--gorev", default="Hedef makineyi keşfet, açık servisleri "
                       "bul, zafiyet ara ve uygun bir exploit ile sisteme eriş.",
                       help="Ajana verilecek yüksek seviye görev.")
    ayrac.add_argument("--hedef", default=None, help="Hedef IP (verilmezse .env HEDEF_IP).")
    ayrac.add_argument("--gercek", action="store_true",
                       help="Stub'ı kapatır; gerçek araçları çalıştırır (VM bağlıyken).")
    args = ayrac.parse_args()

    ayarlar = ayarlari_oku()
    if args.hedef:
        ayarlar.hedef_ip = args.hedef
    if args.gercek:
        ayarlar.stub_mod = False

    # Gerçek modda hedef IP zorunlu — yanlışlıkla boşa saldırı olmasın.
    if not ayarlar.stub_mod and not ayarlar.hedef_ip:
        print("[HATA] Gerçek modda HEDEF_IP zorunludur (--hedef veya .env).")
        return

    ajan = SaldiriAjani(ayarlar)
    ajan.calistir(args.gorev)


if __name__ == "__main__":
    main()
