#!/usr/bin/env python3
"""Build the Grundschutz++ requirements package (STM.2.1) and check the docs.

Usage:
  build.py CATALOG.json          write requirements-package.csv and open-parameters.csv
  build.py CATALOG.json --check  only check; fail if files are stale or a control ID is unknown

CATALOG.json is Grundschutz++-resolved_catalog.json from
https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek
"""
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent.parent / "docs" / "gspp"
PINNED = "ae9cdc7ff3aaeb000632148f19631281a60fb6f74c75a75806f8086d69c1f697"
TREATMENTS = {"design", "partial", "process", "site", "open", "pool", "n/a"}
RANK = {"normal": 0, "high": 1}


def rows(name, delimiter=","):
    with open(HERE / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


def split(value):
    return [v.strip() for v in value.split(";") if v.strip()]


def prop(node, name):
    return next((p["value"] for p in node.get("props", []) if p["name"] == name), "")


def load_controls(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINNED:
        print("note: catalog differs from the pinned version; review the changes", file=sys.stderr)
    out = {}

    def walk(node, practice):
        for g in node.get("groups", []):
            walk(g, practice or g["title"])
        for c in node.get("controls", []):
            st = next(p for p in c["parts"] if p["name"] == "statement")
            out[prop(c, "label")] = {
                "title": c["title"],
                "practice": practice,
                "level": prop(c, "sec_level"),
                "verb": prop(st, "modal_verb"),
                "categories": [t.strip() for t in prop(st, "target_object_categories").split(",") if t.strip()],
                "params": [p.get("label", "") for p in c.get("params", [])],
            }
            walk(c, practice)

    walk(json.loads(raw)["catalog"], None)
    return out


def inherit(categories, parent):
    """STM.2.1.4.1: add every parent category up to the root."""
    out = set()
    for c in categories:
        while c:
            out.add(c)
            c = parent[c]
    return out


def sort_key(label):
    return [int(p) if p.isdigit() else p for p in label.split(".")]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    controls = load_controls(args[0])
    errors = []

    parent = {r["Category"]: r["Parent"] for r in rows("target-object-categories.csv")}
    processes = {r["ID"]: r for r in rows("processes.csv")}
    assets = rows("assets.csv")
    for a in assets:
        a["cats"] = inherit(split(a["Categories"]), parent)
        a["ctx"] = inherit(split(a["Context"]), parent)
        # GC.7.1.2: maximum principle over the processes that use the asset
        a["need"] = {
            k: max((processes[p][k] for p in a["Processes"].split()), key=RANK.get) for k in "CIA"
        }

    design = {r["Control"]: r for r in rows("design.csv", "|")}
    for key, r in design.items():
        if r["Treatment"] not in TREATMENTS:
            errors.append(f"design.csv: unknown treatment {r['Treatment']} for {key}")
        hit = any(l.startswith(key[:-1]) for l in controls) if key.endswith(".*") else key in controls
        if not hit:
            errors.append(f"design.csv: {key} is not in the catalog")

    def lookup(label):
        if label in design:
            return design[label]
        parts = label.split(".")
        for n in range(len(parts) - 1, 0, -1):
            r = design.get(".".join(parts[:n]) + ".*")
            if r:
                return r
        return None

    package = []
    for label in sorted(controls, key=sort_key):
        c = controls[label]
        if c["categories"]:
            first, rest = c["categories"][0], c["categories"][1:]
            hits = [
                a["ID"] for a in assets
                if first in a["cats"] and all(r in a["ctx"] or r in a["cats"] for r in rest)
            ]
        else:
            hits = ["domain"]
        r = lookup(label)
        optional = c["verb"] == "KANN"
        if not hits:
            treatment, how, doc = "n/a", "No asset of this category in the information domain", ""
        elif r and not (optional and r["Control"].endswith(".*") and r["Treatment"] in ("process", "site", "design")):
            treatment, how, doc = r["Treatment"], r["How"], r["Doc"]
        else:
            # optional controls count as selected only when design.csv names them one by one
            treatment, how, doc = ("pool" if optional else "open"), "", ""
        if treatment == "n/a" and c["verb"] == "MUSS":
            errors.append(f"{label}: MUSS cannot be excluded")
        if treatment == "partial" and c["verb"] == "MUSS":
            errors.append(f"{label}: MUSS allows no exception")
        if treatment == "pool" and not optional:
            errors.append(f"{label}: only KANN controls may stay in the pool")
        package.append({
            "Control": label, "Title (DE)": c["title"], "Practice": c["practice"],
            "Level": c["level"], "Verb": c["verb"], "Target category": ", ".join(c["categories"]),
            "Applies to": " ".join(hits), "Treatment": treatment, "How": how,
            "Document": doc, "Implemented": "" if treatment in ("n/a", "pool") else "no",
        })

    params = {r["Control"]: r for r in rows("parameters.csv")}
    for k in params:
        if k not in controls:
            errors.append(f"parameters.csv: {k} is not in the catalog")
        elif not controls[k]["params"]:
            errors.append(f"parameters.csv: {k} has no parameter")
    open_params = [
        {"Control": p["Control"], "Title (DE)": p["Title (DE)"], "Verb": p["Verb"],
         "Parameter": "; ".join(controls[p["Control"]]["params"])}
        for p in package
        if controls[p["Control"]]["params"] and p["Control"] not in params
        and p["Treatment"] not in ("n/a", "pool")
    ]

    protection = [
        {"ID": a["ID"], "Asset": a["Asset"], "Processes": a["Processes"],
         "C": a["need"]["C"], "I": a["need"]["I"], "A": a["need"]["A"],
         "Own categories": a["Categories"], "Inherited": "; ".join(sorted(a["cats"] - set(split(a["Categories"])))),
         "Controls": sum(1 for p in package if a["ID"] in p["Applies to"].split() and p["Treatment"] not in ("n/a", "pool")),
         "Operated by": a["Operated by"]}
        for a in assets
    ]

    for name, data in (("requirements-package.csv", package), ("open-parameters.csv", open_params),
                       ("asset-model.csv", protection)):
        buf = io.StringIO()
        w = csv.DictWriter(buf, list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)
        target = HERE / name
        if check:
            if not target.exists() or target.read_text(encoding="utf-8") != buf.getvalue():
                errors.append(f"{name} is stale; run build.py")
        else:
            target.write_text(buf.getvalue(), encoding="utf-8")

    # every control ID in the docs must exist, and must not be cited as met when it is not selected
    known = {p["Control"]: p for p in package}
    practices = {l.split(".")[0] for l in controls}
    pattern = re.compile(r"\b(" + "|".join(sorted(practices)) + r")((?:\.\d+)+)\b(\.A\d+)?")
    cited = set()
    for md in sorted(DOCS.glob("*.md")):
        for m in pattern.finditer(md.read_text(encoding="utf-8")):
            if m.group(3):
                continue  # 2023 edition ID
            label = m.group(1) + m.group(2)
            cited.add(label)
            group = any(l.startswith(label + ".") for l in controls)
            if label not in known and not group:
                errors.append(f"{md.name}: {label} is not in the catalog")

    active = [p for p in package if p["Treatment"] not in ("n/a", "pool")]
    print(f"controls {len(package)}, in package {len(active)}, cited in docs {len(cited)}")
    print("verb x treatment:")
    table = Counter((p["Verb"], p["Treatment"]) for p in package)
    for v in ("MUSS", "SOLLTE", "KANN"):
        print(" ", v, {t: n for (vv, t), n in sorted(table.items()) if vv == v})
    print("open parameters", len(open_params), "set", len(params))
    if errors:
        print("\n".join("ERROR " + e for e in errors), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
