# AI vs AI — Agentic Saldırı/Savunma Simülasyonu

Computer security term projesi: izole sanal makineler arasında **agentic AI**
ile saldırı ve savunma simülasyonu. Bu repo şu an projenin **saldırı tarafını**
içerir: izole, yetkili bir lab ağında çalışan, Google Gemini'yi "beyin" olarak
kullanan basit ama gerçek bir **ReAct** sızma testi ajanı.

ReAct döngüsü: **gözlemle → düşün → aracı çağır → sonucu gözlemle** (tekrarla).
Gemini her adımda bir araç seçer, biz aracı çalıştırır ve çıktıyı tekrar
Gemini'ye veririz. Her kararın **gerekçesi** ve **MITRE ATT&CK** tekniği
loglanır — bu loglar raporun proof-of-concept kanıtıdır.

## Dizin yapısı

```
.
├── README.md             # bu dosya
├── LICENSE               # MIT
├── CITATION.cff          # chapter + yazılım atıfı
├── .env.example          # ayar şablonu (.env olarak kopyalanır)
├── .gitignore            # .env ve loglar git'e girmez
├── requirements.txt
├── docs/                 # ajan tasarımı, ATT&CK haritası, deney tasarımı
├── setup/                # izole lab / VM kurulum talimatları
├── tests/                # birim + entegrasyon testleri
├── benchmarks/           # metrik scriptleri + ham sonuçlar (CSV)
├── data/                 # küçük temizlenmiş örnek log/pcap (VM imajı YOK)
├── logs/                 # koşu logları (.log + .jsonl) buraya yazılır
├── .github/workflows/    # CI: lint + byte-compile
└── src/
    ├── attacker/         # Kali saldırı ajanı
    │   ├── main.py       # giriş noktası (CLI)
    │   ├── agent.py      # ReAct döngüsü
    │   ├── llm.py        # Gemini beyin
    │   ├── tools.py      # nmap / searchsploit / metasploit / shell (stub destekli)
    │   ├── prompts.py    # sistem talimatı
    │   ├── logger.py     # karar + gerekçe + ATT&CK loglama
    │   └── config.py     # .env okuma
    └── defender/         # savunma ajanı (henüz eklenmedi — placeholder)
```

## Kurulum

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# .env dosyasını açıp GEMINI_API_KEY satırına kendi anahtarınızı yazın.
# Anahtar: https://aistudio.google.com/apikey  (ücretsiz)
```

## Nasıl koşulur

**1) VM yokken — yapıyı test et (STUB modu, varsayılan):**
Gerçek hiçbir araç çalışmaz; nmap/searchsploit/metasploit sahte örnek çıktı
döner. Ajanın karar mantığı uçtan uca test edilir.

```bash
python -m src.attacker.main
```

**2) VM bağlıyken — gerçek saldırı (yalnızca izole lab!):**
`.env`'de `STUB_MOD=false` ve `HEDEF_IP` verin ya da komut satırından:

```bash
python -m src.attacker.main --gercek --hedef 192.168.56.20 \
    --gorev "Hedefteki SMB servisini bul ve uygun exploit ile eriş"
```

Çıktılar `logs/` altında `kosu_<zaman>.log` (insan için) ve
`kosu_<zaman>.jsonl` (benchmark scriptleri için) olarak oluşur.

## Araçlar ve ATT&CK eşlemesi

| Araç | Ne yapar | ATT&CK |
| --- | --- | --- |
| `nmap` | Port/servis taraması | T1046 |
| `searchsploit` | Bilinen exploit arama | T1595 |
| `metasploit` | RPC ile exploit modülü çalıştırma | T1210 |
| `shell` | Kali'de genel komut | T1059 |

## Güvenlik notu (ÖNEMLİ)

- Bu ajan **yalnızca** internet erişimi olmayan, host-only izole lab ağında,
  **kendi** zafiyetli kurban makinenize karşı çalıştırılmak içindir. Yetkisiz
  sistemlere karşı kullanmak yasa dışıdır.
- **API anahtarı asla koda/git'e yazılmaz.** Sadece `.env`'de tutulur; `.env`
  `.gitignore` ile dışarıda bırakılır. Anahtar yanlışlıkla commit edilirse
  git geçmişinde kalır — yeni anahtar alın.
- Gemini API için Kali makinesinin internet erişimi gerekir; bu erişim, hedef
  VM'lerin bulunduğu izole ağdan **ayrı** bir arayüz üzerinden sağlanmalıdır.

## AI-Use beyanı (rapor için)

Saldırı ajanının "beyni" Google Gemini (`gemini-2.0-flash`, AI Studio ücretsiz
API) ile çalışır. Model, araç seçimini ve gerekçesini üretir; araçları ve
döngüyü bu kod yürütür. Bu kullanım raporun AI-Use Declaration bölümünde
açıkça beyan edilmelidir.
