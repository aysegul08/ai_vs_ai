# tests/

Birim ve entegrasyon testleri.

- Ajan mantığı STUB modda uçtan uca test edilebilir (gerçek araç/VM gerekmez):
  `python -m src.attacker.main`
- Buraya `pytest` ile çalışan birim testleri eklenir (ör. araç çıktısı ayrıştırma,
  ReAct döngüsü adım sınırı, log formatı).

Çalıştırma:

```bash
pip install pytest
pytest
```
