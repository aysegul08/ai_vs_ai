"""
llm.py — Gemini "beyin" ile konuşma katmanı.

Google Gemini (AI Studio ücretsiz API) kullanılır. Model adı ve API anahtarı
.env'den gelir; anahtar koda ASLA yazılmaz.

Bu katman tek iş yapar: konuşma geçmişini Gemini'ye yollar, metin cevabı alır.
Cevabın içinden JSON kararı ayıklamayı agent.py yapar.
"""

import json
import re
import time


class GeminiBeyin:
    def __init__(self, ayarlar):
        self.ayarlar = ayarlar
        self._model = None
        if not ayarlar.gemini_api_key:
            # Anahtar yoksa gerçek çağrı yapılamaz; agent.py bunu yakalar.
            return
        try:
            import google.generativeai as genai  # type: ignore
            genai.configure(api_key=ayarlar.gemini_api_key)
            self._model = genai.GenerativeModel(ayarlar.gemini_model)
        except Exception as e:
            print(f"[UYARI] Gemini başlatılamadı: {e}")
            self._model = None

    def hazir_mi(self):
        return self._model is not None

    def dusun(self, sistem_prompt, konusma):
        """
        sistem_prompt: sabit talimat
        konusma: [{"rol": "ajan"/"gozlem", "metin": ...}, ...]
        Dönüş: Gemini'nin ham metin cevabı (içinde JSON karar olmalı).
        """
        if not self.hazir_mi():
            raise RuntimeError(
                "Gemini hazır değil. .env'de GEMINI_API_KEY var mı? "
                "google-generativeai kurulu mu? ('pip install -r requirements.txt')"
            )

        # Konuşmayı tek bir metne düzleştiriyoruz (sade ve okunur tutmak için).
        parcalar = [sistem_prompt, "\n--- KONUŞMA GEÇMİŞİ ---"]
        for m in konusma:
            etiket = "AJAN KARARI" if m["rol"] == "ajan" else "GÖZLEM (araç çıktısı)"
            parcalar.append(f"[{etiket}]\n{m['metin']}")
        parcalar.append("\n--- SIRADAKİ ADIM (sadece JSON döndür) ---")
        istek = "\n\n".join(parcalar)

        # Ücretsiz katmanda kota dakikada birkaç istekle sınırlı. 429 gelirse
        # API'nin önerdiği süre kadar bekleyip tekrar deneriz (en çok 3 kez).
        son_hata = None
        for deneme in range(4):
            try:
                cevap = self._model.generate_content(istek)
                return cevap.text
            except Exception as e:
                mesaj = str(e)
                if "429" not in mesaj and "ResourceExhausted" not in mesaj \
                        and "quota" not in mesaj.lower():
                    raise  # kota dışı bir hata: olduğu gibi yükselt
                son_hata = e
                eslesme = re.search(r"retry_delay.*?seconds:\s*(\d+)", mesaj, re.S)
                bekle = int(eslesme.group(1)) + 2 if eslesme else 30
                # Önerilen bekleme dakikalar yerine saatlerse (ör. >120 sn),
                # bu DAKİKALIK değil GÜNLÜK kota demektir; beklemenin anlamı yok.
                if bekle > 120:
                    raise RuntimeError(
                        f"Gemini GÜNLÜK ücretsiz kota dolmuş görünüyor "
                        f"(API ~{bekle // 3600} saat sonra tekrar deneyin diyor). "
                        f"Çözüm: başka bir Google hesabından ikinci bir API "
                        f"anahtarı kullanın, hafif bir model deneyin "
                        f"(ör. gemini-flash-lite) ya da kotanın sıfırlanmasını "
                        f"bekleyin. Ayrıntı: {son_hata}"
                    )
                print(f"[LLM] Kota aşıldı (429). {bekle} sn bekleniyor... "
                      f"(deneme {deneme + 1}/3)")
                time.sleep(bekle)
        raise RuntimeError(
            f"Gemini kota hatası, tekrar denemeler tükendi: {son_hata}"
        )

    @staticmethod
    def json_ayikla(ham_metin):
        """
        LLM bazen JSON'u ```json ... ``` bloğu içinde döndürür.
        İlk { ile son } arasını alıp parse etmeyi dener.
        """
        metin = ham_metin.strip()
        if "```" in metin:
            # kod bloğu işaretlerini temizle
            metin = metin.split("```")[1]
            if metin.startswith("json"):
                metin = metin[4:]
        bas = metin.find("{")
        son = metin.rfind("}")
        if bas == -1 or son == -1:
            raise ValueError(f"LLM cevabında JSON bulunamadı: {ham_metin[:200]}")
        return json.loads(metin[bas:son + 1])
