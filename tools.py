import json
import yaml


def load(name):
    """Read one data file from the data folder."""
    with open(f"data/{name}.yaml") as f:
        return yaml.safe_load(f)


STYLES = load("styles")
SHOPS = load("shops")
ARTISTS = load("artists")
FAQS = load("faqs")
SHOPS_BY_ID = {s["id"]: s for s in SHOPS}
STYLE_NAMES = {s["id"]: s["name"] for s in STYLES}


def _normalize(text):
    """Lowercase and treat hyphens and underscores as spaces."""
    return text.strip().lower().replace("-", " ").replace("_", " ")


def _resolve_style(style):
    """Match a style by id or name, ignoring case. Returns its id, or None."""
    key = _normalize(style)
    for s in STYLES:
        if key in (_normalize(s["id"]), _normalize(s["name"])):
            return s["id"]
    return None


def _area_matches(shop, area):
    return _normalize(area) in _normalize(shop.get("area") or "")


def _unknown_style(style):
    return {"error": f"Unknown style '{style}'", "valid_styles": list(STYLE_NAMES.values())}


def search_artists(style=None, area=None):
    """Find artists at open shops, filtered by style and/or area."""
    style_id = _resolve_style(style) if style else None
    if style and style_id is None:
        return _unknown_style(style)
    results = []
    for a in ARTISTS:
        shop = SHOPS_BY_ID.get(a.get("shop"))
        if shop and shop["status"] != "open":
            continue
        if style_id and style_id not in (a.get("styles") or []):
            continue
        if area and not (shop and _area_matches(shop, area)):
            continue
        results.append({
            "name": a["name"],
            "shop": shop["name"] if shop else None,
            "area": shop.get("area") if shop else None,
            "styles": [STYLE_NAMES[s] for s in a.get("styles") or []],
            "specialties": a.get("specialties"),
            "website": a.get("website"),
            "instagram": a.get("instagram"),
            "site_rank": a.get("site_rank"),
        })
    return {"artists": results}


def search_shops(style=None, area=None):
    """Find open shops, filtered by style and/or area."""
    style_id = _resolve_style(style) if style else None
    if style and style_id is None:
        return _unknown_style(style)
    results = []
    for s in SHOPS:
        if s["status"] != "open":
            continue
        if style_id and style_id not in (s.get("styles") or []):
            continue
        if area and not _area_matches(s, area):
            continue
        results.append({
            "name": s["name"],
            "area": s.get("area"),
            "styles": [STYLE_NAMES[x] for x in s.get("styles") or []],
            "website": s.get("website"),
            "instagram": s.get("instagram"),
        })
    return {"shops": results}


def get_shop(name):
    """Full details for one shop, including whether it has closed."""
    key = _normalize(name)
    for s in SHOPS:
        if key in _normalize(s["name"]) or key == _normalize(s["id"]):
            shop = {k: v for k, v in s.items() if k != "id"}
            shop["styles"] = [STYLE_NAMES[x] for x in s.get("styles") or []]
            shop["artists"] = [a["name"] for a in ARTISTS if a.get("shop") == s["id"]]
            return shop
    return {"error": f"No shop found matching '{name}'", "known_shops": [s["name"] for s in SHOPS]}


def get_faq(topic):
    """The site's answer for one FAQ topic, like cost or aftercare."""
    key = _normalize(topic)
    for f in FAQS:
        if key == _normalize(f["id"]) or key in f["question"].lower():
            return {"question": f["question"], "answer": f["answer"]}
    return {"error": f"No FAQ found for '{topic}'", "topics": [f["id"] for f in FAQS]}


if __name__ == "__main__":
    tests = [
        ("search_artists(style='black and grey')", search_artists(style="black and grey")),
        ("search_shops(area='East Austin')", search_shops(area="East Austin")),
        ("search_artists(style='fineline')", search_artists(style="fineline")),
        ("get_shop('ancient ink')", get_shop("ancient ink")),
        ("get_faq('cost')", get_faq("cost")),
    ]
    for label, result in tests:
        print(f"\n>>> {label}")
        print(json.dumps(result, indent=2))
