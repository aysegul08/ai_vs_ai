# setup/

İzole lab kurulum talimatları (container değil, VM tabanlı):

- **Ağ:** host-only / izole ağ; makineler birbirine yalnızca özel ağ (ör. Tailscale 100.x) üzerinden ulaşır. Hedef VM'lerin internet erişimi yoktur.
- **Saldırgan:** Kali Linux (bu repodaki `src/attacker` ajanı burada çalışır).
- **Savunma + kurban:** Wazuh (SIEM), pfSense (güvenlik duvarı), Windows 10 / Server (zafiyetli kurban).
- **Zafiyetler:** kurban Windows üzerinde bilinçli olarak bırakılmış zafiyetler (ör. eski SMB).
- **Snapshot:** her koşudan önce temiz snapshot'a dönün.

> VM imajları büyük ve lisanslı olduğundan repoya konmaz; yalnızca kurulum talimatı ve küçük temizlenmiş örnek loglar paylaşılır.
