"""Вкладка «Склад» сайта рецептов: вся номенклатура как в отчёте 1С «Остатки» (Итого / Основной / Тихвин).
Берёт данные прямо из 1С (через наш сервер), без Google-таблицы. На ТТК и расчёты рецептов не влияет."""
import datetime, json, os
from stockimport import norm, wh_label, WH_ORDER, MSK

_VIEW = json.load(open(os.path.join(os.path.dirname(__file__), "stock_view.json"), encoding="utf-8"))
HIDE = set(_VIEW.get("hide", []))
SHOW_ZERO = set(_VIEW.get("show_zero", []))


def _key(name):
    return " ".join(str(name or "").split()).lower()


def build_all(d1c):
    """d1c — ответ сервера action=stock. Возвращает словарь для D.stockAll."""
    whs = list(WH_ORDER)
    rows = []
    seen = set()
    for it in d1c.get("items", []):
        k = _key(it.get("name"))
        if k in HIDE:
            continue
        w = it.get("wh") or {}
        if isinstance(w, list):
            w = {}
        merged = {}
        for name, v in w.items():
            merged[wh_label(name)] = merged.get(wh_label(name), 0.0) + float(v or 0)
        for name, v in merged.items():
            if name not in whs and abs(v) > 1e-9:
                whs.append(name)
        total = round(sum(merged.values()), 3)
        if abs(total) < 1e-9 and not any(abs(v) > 1e-9 for v in merged.values()):
            if k not in SHOW_ZERO or k in seen:
                continue
        seen.add(k)
        rows.append(dict(n=norm(it.get("name")), c=it.get("code") or "", u=str(it.get("unit") or "").strip(),   # единица — только из 1С
                         t=total, w={a: round(b, 3) for a, b in merged.items()}))
    rows.sort(key=lambda r: r["n"].lower())
    tot = {"t": round(sum(r["t"] for r in rows), 2)}
    for w in whs:
        tot[w] = round(sum(r["w"].get(w, 0.0) for r in rows), 2)
    try:
        dt = datetime.datetime.fromisoformat(str(d1c.get("asof"))).astimezone(MSK).strftime("%d.%m.%Y %H:%M")
    except Exception:
        dt = datetime.datetime.now(MSK).strftime("%d.%m.%Y %H:%M")
    return dict(date=dt, org=d1c.get("org", ""), warehouses=whs, total=tot, rows=rows)
