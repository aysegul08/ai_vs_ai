"""
agent.py — ReAct döngüsünün kalbi.

ReAct deseni: GÖZLEMLE → DÜŞÜN → ARACI ÇAĞIR → SONUCU GÖZLEMLE (tekrarla).

Akış:
  1. Gemini'ye sistem promptu + konuşma geçmişi verilir.
  2. Gemini bir JSON karar döndürür (dusunce + arac + arac_arg + attack_teknik).
  3. Seçilen araç çalıştırılır (stub ya da gerçek).
  4. Karar + gerekçe + ATT&CK + çıktı loglanır (proof-of-concept).
  5. Çıktı yeni gözlem olarak geçmişe eklenir ve döngü tekrar eder.
  6. Ajan "bitti" derse ya da maks_adim'a ulaşılırsa döngü durur.
"""

from .llm import GeminiBeyin
from .logger import KararLog
from .prompts import sistem_promptu
from .tools import araclari_olustur


class SaldiriAjani:
    def __init__(self, ayarlar):
        self.ayarlar = ayarlar
        self.araclar = araclari_olustur()
        self.beyin = GeminiBeyin(ayarlar)
        self.log = KararLog(ayarlar.log_dizini)
        self.sistem = sistem_promptu(self.araclar)

    def calistir(self, gorev):
        """Tek bir saldırı turunu (çok adımlı) yürütür."""
        konusma = [{"rol": "gozlem", "metin": f"GÖREV: {gorev}"}]

        print(f"[AJAN] Mod: {'STUB (VM yok)' if self.ayarlar.stub_mod else 'GERÇEK'}")
        print(f"[AJAN] Hedef: {self.ayarlar.hedef_ip or '(belirtilmedi)'}")

        for _ in range(self.ayarlar.maks_adim):
            # 1) DÜŞÜN — Gemini'den bir sonraki kararı al
            ham = self.beyin.dusun(self.sistem, konusma)
            try:
                karar = GeminiBeyin.json_ayikla(ham)
            except Exception as e:
                self.log.sonuc_logla(f"LLM kararı okunamadı: {e}\nHam: {ham[:300]}")
                print(f"[HATA] Karar okunamadı: {e}")
                break

            dusunce = karar.get("dusunce", "(gerekçe yok)")
            arac_adi = karar.get("arac", "")
            arac_arg = karar.get("arac_arg", {}) or {}
            attack = karar.get("attack_teknik", "(etiket yok)")

            # Ajan görevi bitirdi mi?
            if arac_adi == "bitti":
                self.log.sonuc_logla(dusunce)
                print(f"[AJAN] Bitti: {dusunce}")
                break

            # 2) ARACI ÇAĞIR
            arac = self.araclar.get(arac_adi)
            if arac is None:
                cikti = f"[HATA] Bilinmeyen araç: '{arac_adi}'. Geçerli: {list(self.araclar)}"
            else:
                print(f"[AJAN] → {arac_adi}  ({attack})")
                cikti = arac.calistir(arac_arg, self.ayarlar)

            # 3) LOGLA — karar + gerekçe + ATT&CK + çıktı (kanıt)
            self.log.adim_logla(dusunce, arac_adi, arac_arg, attack, cikti)

            # 4) GÖZLEM olarak geçmişe ekle (bir sonraki düşünceyi besler)
            konusma.append({"rol": "ajan", "metin": ham})
            konusma.append({"rol": "gozlem", "metin": cikti})
        else:
            # for döngüsü break'siz bittiyse: adım limiti doldu
            self.log.sonuc_logla("Maksimum adım sayısına ulaşıldı.")
            print("[AJAN] Maksimum adım sayısına ulaşıldı.")

        print(f"[AJAN] Loglar: {self.log.metin_yolu}")
        print(f"[AJAN]        {self.log.jsonl_yolu}")
        return self.log.metin_yolu
