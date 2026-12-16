"""
logger.py — Ajanın her adımını GEREKÇESİYLE birlikte kaydeder.

Bu loglar raporun proof-of-concept kanıtıdır ve "neden böyle yaptınız?"
sorusunun cevabıdır. Her kayıtta:
  - zaman damgası
  - ajanın düşüncesi (neden bu adım)
  - seçilen araç + argümanlar
  - ilgili MITRE ATT&CK tekniği (ör. T1046)
  - aracın çıktısı

İki biçimde yazar:
  - insan için okunur .log dosyası (sunumda/rapor ekinde gösterilir)
  - makine için .jsonl dosyası (benchmark scriptleri bunu okur)
"""

import json
import os
from datetime import datetime, timezone


class KararLog:
    def __init__(self, log_dizini="logs"):
        os.makedirs(log_dizini, exist_ok=True)
        damga = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.metin_yolu = os.path.join(log_dizini, f"kosu_{damga}.log")
        self.jsonl_yolu = os.path.join(log_dizini, f"kosu_{damga}.jsonl")
        self.adim_no = 0
        self._yaz_metin(f"=== Saldırı ajanı koşusu başladı: {damga} ===\n")

    def _zaman(self):
        return datetime.now(timezone.utc).isoformat()

    def _yaz_metin(self, satir):
        with open(self.metin_yolu, "a", encoding="utf-8") as f:
            f.write(satir + "\n")

    def _yaz_jsonl(self, kayit):
        with open(self.jsonl_yolu, "a", encoding="utf-8") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")

    def adim_logla(self, dusunce, arac, arac_arg, attack_teknik, cikti):
        """Bir ReAct adımını tam olarak kaydeder."""
        self.adim_no += 1
        kayit = {
            "adim": self.adim_no,
            "zaman": self._zaman(),
            "dusunce": dusunce,            # ajan NEDEN bu adımı seçti
            "arac": arac,                   # hangi araç
            "arac_arg": arac_arg,           # hangi argümanlarla
            "attack_teknik": attack_teknik, # ör. "T1046 - Ağ Taraması"
            "cikti_ozet": (cikti or "")[:2000],  # log şişmesin diye kısaltılmış
        }
        self._yaz_jsonl(kayit)

        # İnsan için okunur blok
        self._yaz_metin(f"\n----- ADIM {self.adim_no} [{kayit['zaman']}] -----")
        self._yaz_metin(f"[DÜŞÜNCE]  {dusunce}")
        self._yaz_metin(f"[ATT&CK]   {attack_teknik}")
        self._yaz_metin(f"[ARAÇ]     {arac}  arg={arac_arg}")
        self._yaz_metin(f"[ÇIKTI]\n{cikti}")

    def sonuc_logla(self, mesaj):
        self._yaz_metin(f"\n=== SONUÇ ===\n{mesaj}")
        self._yaz_jsonl({"adim": "SONUC", "zaman": self._zaman(), "mesaj": mesaj})
