import unicodedata

from currelabot.models import Alert, Offer


def _normalize_text(t: str) -> str:
    decomp = unicodedata.normalize("NFD", t)

    wo_accents = "".join(
        c for c in decomp if unicodedata.category(c) != "Mn"
    )

    return wo_accents.casefold().strip()

def matches_alert(o: Offer, a: Alert) -> bool:
    if not a.active:
        return False

    searchable_t = _normalize_text(f"{o.title} {o.comp}")

    kws = [
        _normalize_text(kw)
        for kw in a.keywords.split(",")
        if kw.strip()
    ]

    if kws and not any(kw in searchable_t for kw in kws):
        return False

    if a.location and _normalize_text(a.location) not in _normalize_text(o.location):
        return False

    return not (a.type and _normalize_text(a.type) != _normalize_text(o.type))

def filter_offs_for_alerts(offs: list[Offer], a: Alert) -> list[Offer]:
    return [o for o in offs if matches_alert(o, a)]
