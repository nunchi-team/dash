#!/usr/bin/env python3
"""Разведка 1С: какие поля есть у накладных, счетов, организаций, банковских счетов, номенклатуры.
Названия полей кладёт в robot/status/metadata.json (там нет данных).
Примеры записей (с реальными данными!) кладёт ЗАШИФРОВАННО в robot/status/probe.enc (пароль сайта).
Запускается из workflow, если в репозитории есть файл robot/test/probe.flag."""
import base64, json, os, re, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_managers as B

user, pw, site = (os.environ.get(k, '').strip() for k in ('ODATA_USER', 'ADMIN_KEY', 'SITE_PASSWORD'))
ROOT = B.ROOT
out_dir = os.path.join(ROOT, 'robot', 'status'); os.makedirs(out_dir, exist_ok=True)
samples = {}
try:
    samples = B.api_export('probe', pw)
    samples['print_sample'] = B.api_export('sample', pw)
    samples['sales_dec'] = B.api_export('sales&from=2026-12-01&to=2026-12-31', pw)
    try:
        _k = os.environ.get('STOCK_KEY', '').strip() or pw
        with urllib.request.urlopen(urllib.request.Request(B.API + '?action=stock&fresh=1&key=' + urllib.parse.quote(_k), headers={'User-Agent': 'nunchi-robot'}), timeout=300) as _r:
            samples['stock_report'] = json.loads(_r.read().decode('utf-8'))
    except Exception as _e:
        samples['stock_report'] = {'ОШИБКА': str(_e)[:200]}
    samples['docsum_dec'] = B.api_export('docsum&from=2026-12-01&to=2026-12-31', pw)
    samples['sales_dec_to25'] = B.api_export('sales&from=2026-12-01&to=2026-12-25', pw)
    samples['sales_nov'] = B.api_export('sales&from=2026-11-01&to=2026-11-30', pw)
except Exception as e:
    samples = {'ОШИБКА': str(e)[:300]}
# названия полей (без данных) — открыто; сами записи — только зашифрованно
def keys_of(v):
    if isinstance(v, list) and v and isinstance(v[0], dict):
        return {k: (type(x).__name__ if not isinstance(x, list) else {'таблица': keys_of(x)}) for k, x in v[0].items()}
    if isinstance(v, dict):
        return {k: type(x).__name__ for k, x in v.items()}
    return str(v)[:200]
meta = {'errors': [], 'fields': {k: keys_of(v) for k, v in samples.items()}}
json.dump(meta, open(os.path.join(out_dir, 'metadata.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
B_ = B.encrypt_page.__globals__
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
salt, iv = os.urandom(16), os.urandom(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=300000).derive(site.encode())
ct = AESGCM(key).encrypt(iv, json.dumps(samples, ensure_ascii=False).encode('utf-8'), None)
b = lambda x: base64.b64encode(x).decode()
json.dump({'s': b(salt), 'i': b(iv), 'c': b(ct), 'n': 300000}, open(os.path.join(out_dir, 'probe.enc'), 'w'))
print('probe готов')
