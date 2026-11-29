import sys
import yaml


def load(name):
    """Read one data file from the data folder."""
    with open(f"data/{name}.yaml") as f:
        return yaml.safe_load(f)


styles = load("styles")
faqs = load("faqs")
shops = load("shops")
artists = load("artists")

errors = []    # must be fixed: the data is wrong or inconsistent
warnings = []  # worth fixing: the data is incomplete


def unique_ids(items, label):
    """Collect each file's ids, flagging any id used twice."""
    seen = set()
    for item in items:
        if item["id"] in seen:
            errors.append(f"{label}: duplicate id '{item['id']}'")
        seen.add(item["id"])
    return seen


def check_url(url, where):
    """Links must be full https:// URLs."""
    if url and not url.startswith("https://"):
        errors.append(f"{where}: link should start with https:// ({url})")


style_ids = unique_ids(styles, "styles")
unique_ids(faqs, "faqs")
shop_ids = unique_ids(shops, "shops")
unique_ids(artists, "artists")
open_shop_ids = {s["id"] for s in shops if s["status"] == "open"}

for s in shops:
    where = f"shops: {s['id']}"
    if s["status"] not in ("open", "closed"):
        errors.append(f"{where}: status must be open or closed")
    for style in s.get("styles") or []:
        if style not in style_ids:
            errors.append(f"{where}: unknown style '{style}'")
    check_url(s.get("website"), where)
    check_url(s.get("instagram"), where)
    if s["status"] == "open":
        for field in ["address", "website", "instagram", "booking"]:
            if not s.get(field):
                warnings.append(f"{where}: missing {field}")

for a in artists:
    where = f"artists: {a['id']}"
    shop = a.get("shop")
    if shop is None:
        warnings.append(f"{where}: no shop listed")
    elif shop not in shop_ids:
        errors.append(f"{where}: unknown shop '{shop}'")
    elif shop not in open_shop_ids:
        errors.append(f"{where}: works at closed shop '{shop}'")
    for style in a.get("styles") or []:
        if style not in style_ids:
            errors.append(f"{where}: unknown style '{style}'")
    if not a.get("styles"):
        warnings.append(f"{where}: no styles listed")
    check_url(a.get("website"), where)
    check_url(a.get("instagram"), where)

for f in faqs:
    if "TO CONFIRM" in f["answer"]:
        errors.append(f"faqs: {f['id']} still says TO CONFIRM")

print(f"{len(warnings)} warnings")
for w in warnings:
    print("  WARN ", w)
print(f"{len(errors)} errors")
for e in errors:
    print("  ERROR", e)

sys.exit(1 if errors else 0)
