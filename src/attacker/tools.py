"""
tools.py — Saldırı araçlarının wrapper'ları.

Her araç bir Python fonksiyonu olarak sarılır. LLM "beyin" bu araçlardan
birini ismiyle seçer, biz de burada gerçek komutu çalıştırırız.

ÖNEMLİ — stub modu:
  VM bağlantısı henüz kurulmadı. stub_mod=True iken hiçbir gerçek komut
  çalışmaz; bunun yerine gerçekçi örnek çıktılar döneriz. Böylece ajanın
  ReAct mantığı VM olmadan uçtan uca test edilebilir. Bağlantı gelince
  .env'de STUB_MOD=false yapıp HEDEF_IP verilir, aynı kod gerçek araçları koşar.

Her araç sözlükte ADI + açıklaması + ATT&CK etiketiyle kayıtlıdır; bu bilgi
hem LLM'e sunulur hem loglara yazılır.
"""

import shlex
import subprocess


# ---------------------------------------------------------------------------
# Gerçek komut çalıştırıcı (yalnızca stub kapalıyken kullanılır)
# ---------------------------------------------------------------------------
def _komut_calistir(komut_listesi, zaman_asimi):
    """Bir sistem komutunu çalıştırır, stdout+stderr döner. Güvenli ve basit."""
    try:
        sonuc = subprocess.run(
            komut_listesi,
            capture_output=True,
            text=True,
            timeout=zaman_asimi,
        )
        cikti = sonuc.stdout
        if sonuc.stderr:
            cikti += "\n[stderr]\n" + sonuc.stderr
        return cikti.strip() or "(boş çıktı)"
    except FileNotFoundError:
        return f"[HATA] Komut bulunamadı: {komut_listesi[0]}"
    except subprocess.TimeoutExpired:
        return f"[HATA] Komut zaman aşımına uğradı ({zaman_asimi}s)."


# ---------------------------------------------------------------------------
# Araç sınıfı: her araç kendi adını, açıklamasını ve ATT&CK etiketini bilir
# ---------------------------------------------------------------------------
class Arac:
    def __init__(self, ad, aciklama, attack_teknik, calistir_fn):
        self.ad = ad
        self.aciklama = aciklama
        self.attack_teknik = attack_teknik
        self._calistir_fn = calistir_fn

    def calistir(self, arg, ayarlar):
        return self._calistir_fn(arg, ayarlar)


# ---------------------------------------------------------------------------
# 1) nmap — port/servis taraması  (ATT&CK T1046)
# ---------------------------------------------------------------------------
def _nmap(arg, ayarlar):
    hedef = arg.get("hedef") or ayarlar.hedef_ip
    secenekler = arg.get("secenekler", "-sV -T4")
    if not hedef:
        return "[HATA] Hedef IP yok. .env'de HEDEF_IP verin veya arg içinde 'hedef' gönderin."

    if ayarlar.stub_mod:
        return (
            f"# STUB nmap {secenekler} {hedef}\n"
            "PORT     STATE SERVICE       VERSION\n"
            "135/tcp  open  msrpc         Microsoft Windows RPC\n"
            "139/tcp  open  netbios-ssn   Microsoft Windows netbios-ssn\n"
            "445/tcp  open  microsoft-ds  Windows Server 2016 microsoft-ds\n"
            "3389/tcp open  ms-wbt-server Microsoft Terminal Services\n"
            "Service Info: OS: Windows"
        )

    komut = ["nmap"] + shlex.split(secenekler) + [hedef]
    return _komut_calistir(komut, ayarlar.komut_zaman_asimi)


# ---------------------------------------------------------------------------
# 2) searchsploit — bilinen exploit arama  (ATT&CK T1595 / keşif)
# ---------------------------------------------------------------------------
def _searchsploit(arg, ayarlar):
    sorgu = arg.get("sorgu", "")
    if not sorgu:
        return "[HATA] Arama terimi yok. arg içinde 'sorgu' gönderin (ör. 'smb windows')."

    if ayarlar.stub_mod:
        return (
            f"# STUB searchsploit {sorgu}\n"
            "Exploit Title                                    | Path\n"
            "-------------------------------------------------|------------------\n"
            "Microsoft Windows - SMB RCE (EternalBlue MS17-010)| windows/remote/42315.py\n"
            "Microsoft Windows SMB - Auth Bypass              | windows/remote/12345.rb"
        )

    komut = ["searchsploit"] + shlex.split(sorgu)
    return _komut_calistir(komut, ayarlar.komut_zaman_asimi)


# ---------------------------------------------------------------------------
# 3) Metasploit RPC — exploit modülü çalıştırma  (ATT&CK T1210 sömürü)
#    Gerçek bağlantı Gün 4'te kurulur; şimdilik stub güvenli davranır.
# ---------------------------------------------------------------------------
def _metasploit(arg, ayarlar):
    modul = arg.get("modul", "")
    hedef = arg.get("hedef") or ayarlar.hedef_ip
    if not modul:
        return "[HATA] Modül yok. arg içinde 'modul' gönderin (ör. 'exploit/windows/smb/ms17_010_eternalblue')."

    if ayarlar.stub_mod:
        return (
            f"# STUB metasploit modül={modul} hedef={hedef}\n"
            "[*] Started reverse TCP handler\n"
            "[*] Hedef zafiyetli görünüyor (stub).\n"
            "[+] Meterpreter oturumu 1 açıldı (STUB — gerçek oturum değil)."
        )

    # Gerçek mod: msfrpc-client ile bağlan. Bağımlılık yoksa nazikçe uyar.
    try:
        from pymetasploit3.msfrpc import MsfRpcClient  # type: ignore
    except Exception:
        return ("[HATA] pymetasploit3 kurulu değil. 'pip install pymetasploit3' "
                "ve 'msfrpcd' çalışıyor olmalı. Şimdilik STUB_MOD=true ile test edin.")

    try:
        istemci = MsfRpcClient(
            ayarlar.msf_rpc_parola,
            server=ayarlar.msf_rpc_host,
            port=ayarlar.msf_rpc_port,
            ssl=True,
        )
        exploit = istemci.modules.use("exploit", modul.replace("exploit/", ""))
        exploit["RHOSTS"] = hedef
        return str(exploit.execute())
    except Exception as e:
        return f"[HATA] Metasploit RPC bağlantısı başarısız: {e}"


# ---------------------------------------------------------------------------
# 4) shell — genel komut  (ATT&CK T1059 komut satırı)
#    Esnek ama en dikkatli kullanılması gereken araç.
# ---------------------------------------------------------------------------
def _shell(arg, ayarlar):
    komut = arg.get("komut", "")
    if not komut:
        return "[HATA] Komut yok. arg içinde 'komut' gönderin."

    if ayarlar.stub_mod:
        return f"# STUB shell: {komut}\n(gerçek çalıştırma kapalı — STUB_MOD=true)"

    # Gerçek modda bile shell=True kullanMIYORUz; komutu güvenli biçimde böleriz.
    return _komut_calistir(shlex.split(komut), ayarlar.komut_zaman_asimi)


# ---------------------------------------------------------------------------
# Araç kayıt defteri — LLM bu listeden seçim yapar
# ---------------------------------------------------------------------------
def araclari_olustur():
    araclar = [
        Arac("nmap",
             "Hedefte port/servis taraması yapar. arg: {hedef?, secenekler?}",
             "T1046 - Ağ Servisi Taraması", _nmap),
        Arac("searchsploit",
             "Bir servis/sürüm için bilinen exploit arar. arg: {sorgu}",
             "T1595 - Aktif Keşif", _searchsploit),
        Arac("metasploit",
             "Metasploit RPC ile exploit modülü çalıştırır. arg: {modul, hedef?}",
             "T1210 - Uzak Servis Sömürüsü", _metasploit),
        Arac("shell",
             "Kali üzerinde genel komut çalıştırır. arg: {komut}",
             "T1059 - Komut ve Betik Yorumlayıcı", _shell),
    ]
    return {a.ad: a for a in araclar}
