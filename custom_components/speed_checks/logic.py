"""Čistá logika bez Home Assistantu – validace, slučování, text upozornění."""
from datetime import date, time, timedelta

KEEP_DAYS = 7  # kolik dní zpátky držet staré záznamy (kvůli kalendáři)


def _time(value) -> str | None:
    if value in (None, ""):
        return None
    if isinstance(value, int):  # YAML 1.1 čte neuvozovkované 7:30 jako 450 (minuty)
        return time(value // 60, value % 60).strftime("%H:%M")
    if isinstance(value, time):
        return value.strftime("%H:%M")
    h, m = str(value).strip().split(":")[:2]
    return time(int(h), int(m)).strftime("%H:%M")


def parse_items(raw) -> list[dict]:
    """Seznam od AI → normalizované položky. Chyba = ValueError s číslem položky."""
    if not isinstance(raw, list):
        raise ValueError("očekávám seznam položek")
    out = []
    for n, item in enumerate(raw, 1):
        try:
            loc = str(item["location"]).strip()
            if not loc:
                raise ValueError("prázdná lokalita")
            out.append({
                "date": date.fromisoformat(str(item["date"])).isoformat(),
                "start": _time(item.get("start")),
                "end": _time(item.get("end")),
                "location": loc,
            })
        except (KeyError, TypeError, ValueError, AttributeError) as err:
            raise ValueError(f"položka {n}: {err!r}") from err
    return out


def merge(existing: list[dict], new: list[dict], today: date) -> list[dict]:
    """Sloučí bez duplicit (stejný den + začátek + místo), zahodí staré, seřadí."""
    cutoff = (today - timedelta(days=KEEP_DAYS)).isoformat()
    keep = {(i["date"], i["start"] or "", i["location"]): i for i in existing + new if i["date"] >= cutoff}
    return sorted(keep.values(), key=lambda i: (i["date"], i["start"] or ""))


def span(item: dict) -> str:
    if not item["start"]:
        return "čas neuveden"
    return f"{item['start']}–{item['end']}" if item["end"] else item["start"]


def day_message(items: list[dict], day: date) -> tuple[str, str] | None:
    """(titulek, text) pro daný den, nebo None když se neměří."""
    todays = [i for i in items if i["date"] == day.isoformat()]
    if not todays:
        return None
    lines = [f"{span(i)} – {i['location']}" for i in todays]
    return f"🚓 Dnes se měří rychlost ({len(todays)}×)", "\n".join(lines)
