#!/usr/bin/env python3
"""Export the family archive (explorer-data.json) to GEDCOM 5.5.1.

Usage: python export_gedcom.py [explorer-data.json] [-o out.ged]
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_DATA = HERE.parent / "explorer-data.json"
DEFAULT_OUT = HERE / "out" / "family.ged"

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def ged_date(s):
    """Best-effort conversion of our free-text dates to GEDCOM date values."""
    if not s:
        return None
    s = str(s).strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        y, mo, d = m.groups()
        return f"{int(d)} {MONTHS[int(mo) - 1]} {y}"
    m = re.fullmatch(r"(\d{4})-(\d{2})", s)
    if m:
        return f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    m = re.match(r"c\.?\s*(\d{4})", s)
    if m:
        return f"ABT {m.group(1)}"
    m = re.fullmatch(r"(\d{4})", s)
    if m:
        return m.group(1)
    # ranges / something exotic: keep as free text if it looks date-ish
    return s.upper() if re.search(r"\d", s) else None


def place_for(person, etype):
    for e in person.get("events") or []:
        if e.get("type") == etype and e.get("place_name"):
            return e.get("place_name")
    return None


def esc(text):
    return str(text).replace("\n", " ").strip()


def build(data):
    persons = data["persons"]

    # Unlinked alternative candidates (e.g. the alternate recorded father in
    # DSP-0004) have no links to the charted line; genealib would draw them as
    # disconnected blocks, so leave them out of the export. Step-line people
    # (flag `step`) stay in, attached to their step parent with FAMC + PEDI step
    # so the viewer draws them inside the tree.
    excluded = set()
    for pid, p in persons.items():
        if p.get("step") and not p.get("step_parent_id"):
            # step-line descendants with a real parent link (e.g. the children of
            # a stepchild) are kept through that parent; drop only the unattached
            if not (p.get("father_id") or p.get("mother_id") or p.get("spouses") or p.get("children")):
                excluded.add(pid)
            continue
        if not (p.get("father_id") or p.get("mother_id") or p.get("spouses") or p.get("children") or p.get("step_parent_id")):
            excluded.add(pid)

    lines = []
    w = lines.append

    w("0 HEAD")
    w("1 SOUR FAMILYARCHIVE")
    w("2 NAME The de Courcey & Alloway Family Archive")
    w("1 GEDC")
    w("2 VERS 5.5.1")
    w("2 FORM LINEAGE-LINKED")
    w("1 CHAR UTF-8")
    w("1 SUBM @U1@")
    w("0 @U1@ SUBM")
    w("1 NAME Family Research")

    # Families: keyed by (father, mother)
    fams = {}  # key -> {"husb": id, "wife": id, "children": [ids]}
    for pid, p in persons.items():
        if pid in excluded:
            continue
        f, m = p.get("father_id"), p.get("mother_id")
        if f or m:
            key = (f, m)
            fams.setdefault(key, {"husb": f, "wife": m, "children": []})["children"].append(pid)
        for sp in p.get("spouses") or []:
            sid = sp.get("id")
            if not sid or sid not in persons:
                continue
            # spouse pair already covered by an existing child-bearing family?
            covered = any(
                (k[0] == pid and k[1] == sid) or (k[0] == sid and k[1] == pid) for k in fams
            )
            if not covered:
                # place the one with a recorded father/mother role first
                if persons[sid].get("father_id") is not None or persons[pid].get("mother_id") is not None:
                    key = (sid, pid)
                else:
                    key = (pid, sid)
                fams.setdefault(key, {"husb": key[0], "wife": key[1], "children": []})

    # Infer sex only from explicit parent-role references (father_id/mother_id).
    # Spouse-pair order is not reliable evidence of sex, so leave those U.
    sex = {}
    for pid, p in persons.items():
        if pid in excluded:
            continue
        if p.get("father_id"):
            sex[p["father_id"]] = "M"
        if p.get("mother_id"):
            sex[p["mother_id"]] = "F"

    # Step-line: attach each stepchild to their step parent's family (FAMC + PEDI step),
    # creating a single-parent family for the step parent when none exists yet.
    step_famc = set()
    for pid, p in persons.items():
        if pid in excluded or not p.get("step"):
            continue
        sp = p.get("step_parent_id")
        if not sp or sp not in persons or sp in excluded:
            if not (p.get("father_id") or p.get("mother_id")):
                excluded.add(pid)
            continue
        target = None
        for key, f in fams.items():
            if sp in (f["husb"], f["wife"]):
                target = key
                break
        if target is None:
            key = (sp, None) if sex.get(sp) != "F" else (None, sp)
            fams.setdefault(key, {"husb": key[0], "wife": key[1], "children": []})
            target = key
        fams[target]["children"].append(pid)
        step_famc.add(pid)

    # ensure deterministic ids
    fam_items = sorted(fams.items(), key=lambda kv: (str(kv[1]["husb"]), str(kv[1]["wife"])))
    fam_id = {}
    for i, (key, f) in enumerate(fam_items, 1):
        fid = f"F{i}"
        fam_id[key] = fid
        f["id"] = fid

    # index: person -> FAMC (as child) and FAMS
    famc = {}
    fams_of = {}
    for key, f in fam_items:
        for c in f["children"]:
            famc.setdefault(c, f["id"])
        for role in ("husb", "wife"):
            if f[role]:
                fams_of.setdefault(f[role], []).append(f["id"])

    places = data.get("places") or {}

    def place_lines(place_name, place_id, level=2):
        w(f"{level} PLAC {esc(place_name)}")
        pl = places.get(place_id) if place_id else None
        if isinstance(pl, dict) and pl.get("lat") is not None and pl.get("lng") is not None:
            lat, lng = float(pl["lat"]), float(pl["lng"])
            w(f"{level + 1} MAP")
            w(f"{level + 2} LATI {'N' if lat >= 0 else 'S'}{abs(lat):.4f}")
            w(f"{level + 2} LONG {'E' if lng >= 0 else 'W'}{abs(lng):.4f}")

    def place_event(p, etype):
        for e in p.get("events") or []:
            if e.get("type") == etype and e.get("place_name"):
                return e
        return None

    for pid in sorted(persons):
        if pid in excluded:
            continue
        p = persons[pid]
        xref = f"@{pid}@"
        w(f"0 {xref} INDI")
        name = esc(p.get("name") or p.get("short_name") or pid)
        w(f"1 NAME {name}")
        w(f"1 SEX {sex.get(pid, 'U')}")
        # birth
        bdate = ged_date(p.get("birth"))
        be = place_event(p, "Birth")
        if bdate or be:
            w("1 BIRT")
            if bdate:
                w(f"2 DATE {bdate}")
            if be:
                place_lines(be["place_name"], be.get("place_id"))
        # death
        ddate = ged_date(p.get("death"))
        de = place_event(p, "Death")
        if ddate or de:
            w("1 DEAT")
            if ddate:
                w(f"2 DATE {ddate}")
            if de:
                place_lines(de["place_name"], de.get("place_id"))
        # other events
        for e in p.get("events") or []:
            et = (e.get("type") or "").upper()
            if et in ("BIRTH", "DEATH"):
                continue
            tag = None
            if et in ("BAPTISM",):
                tag = "BAPM"
            elif et in ("BURIAL",):
                tag = "BURI"
            elif et in ("CENSUS",):
                tag = "CENS"
            elif et in ("MARRIAGE",):
                tag = "MARR"
            if not tag:
                continue
            ed = ged_date(e.get("date") or str(e.get("year") or ""))
            if not ed and not e.get("place_name"):
                continue
            w(f"1 {tag}")
            if ed:
                w(f"2 DATE {ed}")
            if e.get("place_name"):
                place_lines(e["place_name"], e.get("place_id"))
            if e.get("desc"):
                w(f"2 NOTE {esc(e['desc'])}")
        if famc.get(pid):
            w(f"1 FAMC @{famc[pid]}@")
            if pid in step_famc:
                w("2 PEDI step")
        for fid in fams_of.get(pid, []):
            w(f"1 FAMS @{fid}@")
        # notes / sources
        note = p.get("summary") or ""
        extra = p.get("notes") or ""
        if note:
            w(f"1 NOTE {esc(note)}")
        if extra:
            w(f"1 NOTE {esc(extra)}")
        for sid in p.get("source_ids") or []:
            w(f"1 SOUR @{sid}@")
        w("")

    for key, f in fam_items:
        w(f"0 @{f['id']}@ FAM")
        if f["husb"]:
            w(f"1 HUSB @{f['husb']}@")
        if f["wife"]:
            w(f"1 WIFE @{f['wife']}@")
        for c in sorted(f["children"]):
            w(f"1 CHIL @{c}@")
        w("")

    # sources referenced above (as placeholder records so links resolve)
    seen = set()
    for pid in sorted(persons):
        for sid in persons[pid].get("source_ids") or []:
            if sid in seen:
                continue
            seen.add(sid)
            src = (data.get("sources") or {}).get(sid, {})
            title = src.get("title") if isinstance(src, dict) else None
            w(f"0 @{sid}@ SOUR")
            w(f"1 TITL {esc(title or sid)}")
            w("")

    w("0 TRLR")
    return "\n".join(lines) + "\n"


def main():
    args = sys.argv[1:]
    out = DEFAULT_OUT
    data_path = DEFAULT_DATA
    if "-o" in args:
        i = args.index("-o")
        out = Path(args[i + 1])
        del args[i : i + 2]
    if args:
        data_path = Path(args[0])
    data = json.loads(data_path.read_text())
    text = build(data)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    n_indi = sum(1 for line in text.splitlines() if line.startswith("0 @") and line.endswith(" INDI"))
    skipped = len(data['persons']) - n_indi
    print(f"wrote {out} ({len(text.splitlines())} lines, {n_indi} people" + (f"; {skipped} unlinked/step skipped" if skipped else "") + ")")


if __name__ == "__main__":
    main()
