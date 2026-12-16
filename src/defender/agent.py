"""Triage a pfSense/Snort alert and optionally summarize it with Gemini."""

import argparse
import getpass
from ipaddress import ip_address
import json
import os
from pathlib import Path
from random import uniform
import re
import sys
from time import sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen


DEFAULT_MODEL = "gemini-3.1-flash-lite"
RESPONSE_TIMEOUT = 75
SNORT_RULE_ID = "100110"
DEMO_ALERT = {
    "rule": {"id": SNORT_RULE_ID, "level": 5},
    "full_log": "[1:1000001:1] LAB ICMP Ping Test {ICMP}",
}


def summarize_metadata(alert):
    if isinstance(alert, dict) and "_source" in alert:
        alert = alert["_source"]
    if not isinstance(alert, dict) or not isinstance(alert.get("rule"), dict):
        raise ValueError("Tek bir Wazuh alarmı içeren JSON nesnesi bekleniyor.")

    rule = alert["rule"]
    if str(rule.get("id")) != SNORT_RULE_ID:
        raise ValueError(f"Bu araç Wazuh kuralı {SNORT_RULE_ID} için hazırlanmıştır.")
    level = rule.get("level")
    if type(level) is not int or not 0 <= level <= 16:
        raise ValueError("Wazuh alarm seviyesi geçersiz.")

    raw_log = alert.get("full_log")
    lab_ping = isinstance(raw_log, str) and bool(
        re.search(r"\[1:1000001:[0-9]+\] LAB ICMP Ping Test \{ICMP\}", raw_log)
    )
    return {
        "event_source": "pfSense Snort",
        "wazuh_rule_id": SNORT_RULE_ID,
        "wazuh_level": level,
        "event_type": "Controlled lab ICMP ping test" if lab_ping else "Snort IDS alert",
    }


def triage(alert, metadata):
    """Decide locally before consulting Gemini. Keep identifiers local."""
    event = alert.get("_source", alert)
    record = {
        "alert_id": event.get("id"),
        "alert_timestamp": event.get("timestamp"),
        **metadata,
    }
    if metadata["event_type"] == "Controlled lab ICMP ping test":
        return {**record, "decision": "record_test"}

    data = event.get("data")
    source = data.get("srcip") if isinstance(data, dict) else None
    record["decision"] = "review_alert"
    if isinstance(source, str):
        try:
            address = ip_address(source)
        except ValueError:
            return record
        if not (address.is_unspecified or address.is_loopback or address.is_multicast):
            record["source_ip_for_review"] = str(address)
    return record


def gemini_summary(metadata, model, api_key):
    if not re.fullmatch(r"gemini-[a-z0-9][a-z0-9.-]*", model):
        raise ValueError("Geçerli bir Gemini model kimliği gir.")
    prompt = (
        "Bir ders projesindeki IDS alarmını verilen alanlara dayanarak Türkçe özetle. "
        "Olay ve Bulgular başlıkları altında en fazla dört cümle yaz. "
        "Kontrollü ICMP testi için yalnızca bu test paketinin Snort tarafından "
        "algılandığını ve ilgili uyarının Wazuh'ta kayda geçtiğini belirt. "
        "Genel aktarım başarısı, saldırı, engelleme, etki veya başka bir inceleme çıkarımı yapma. "
        "Verilmeyen zaman damgası veya adresleri ekleme.\n\n"
        + json.dumps(metadata, ensure_ascii=False)
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    body = json.dumps(payload).encode("utf-8")
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=RESPONSE_TIMEOUT) as response:
                result = json.load(response)
            break
        except HTTPError as error:
            if error.code != 503 or attempt == 2:
                raise
            error.close()
            print("Gemini geçici olarak kullanılamıyor. Yeniden deneniyor…", file=sys.stderr)
            sleep(2 ** (attempt + 1) + uniform(0, 0.25))

    for candidate in result.get("candidates", []):
        parts = candidate.get("content", {}).get("parts", [])
        answer = "\n".join(part.get("text", "") for part in parts if not part.get("thought"))
        if answer.strip():
            return answer.strip()
    raise ValueError("Gemini metin içeren bir yanıt döndürmedi.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="Use the lab ping sample.")
    source.add_argument("--alert", type=Path, help="Read one Wazuh alert as a JSON file.")
    parser.add_argument("--preview", action="store_true", help="Show event metadata without an API call.")
    parser.add_argument("--model", default=os.getenv("GEMINI_MODEL", DEFAULT_MODEL), help="Gemini model ID.")
    args = parser.parse_args()

    try:
        alert = DEMO_ALERT if args.demo else json.loads(args.alert.read_text(encoding="utf-8-sig"))
        metadata = summarize_metadata(alert)
        result = triage(alert, metadata)
        if args.preview:
            print(json.dumps(result, indent=2))
            return 0
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key and sys.stdin.isatty():
            api_key = getpass.getpass("Gemini API anahtarı (girdi gizlenir): ").strip()
        if not api_key:
            raise ValueError("GEMINI_API_KEY ayarlanmalı veya anahtar istemde girilmeli.")
        result.update(model=args.model, summary=gemini_summary(metadata, args.model, api_key))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except HTTPError as error:
        print(f"Gemini API HTTP {error.code} döndürdü.", file=sys.stderr)
        return 1
    except TimeoutError:
        print(f"Gemini ({args.model}) yanıtı beklenirken zaman aşımına uğradı.", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"Hata: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
