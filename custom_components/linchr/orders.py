"""Validate time ranges and return only the public order fields."""

from datetime import datetime, timedelta, timezone

TZ = timezone(timedelta(hours=8))


def window(start, end):
    a, b = (datetime.fromisoformat(x) for x in (start, end))
    if (
        a.tzinfo is None
        or b.tzinfo is None
        or not timedelta(0) < b - a <= timedelta(days=31)
    ):
        raise ValueError
    return a.astimezone(TZ), b.astimezone(TZ)


def project(data, page, size):
    total = data.get("total")
    if total is not None:
        if not str(total).isdecimal():
            raise ValueError
        total = int(total)
    rows = data.get("orderList")
    if rows is None and total == 0:
        rows = []
    if not isinstance(rows, list) or len(rows) > size:
        raise ValueError
    cleaned = []
    for raw in rows:
        if not isinstance(raw, dict):
            raise ValueError
        item = {k: raw.get(k) for k in ("starttime", "endtime", "power", "chargeway")}
        item["orderid"] = raw.get("orderid") or raw.get("orderno") or None
        if any(
            v is not None and type(v) not in (int, float, str) for v in item.values()
        ):
            raise ValueError
        cleaned.append(item)
    count = (page - 1) * size + len(rows)
    if total is not None and (count > total or (count < total and len(rows) != size)):
        raise ValueError
    return dict(
        orders=cleaned,
        total=total,
        page=page,
        size=size,
        complete=(count == total if total is not None else len(rows) < size),
    )
