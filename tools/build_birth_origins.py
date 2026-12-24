#!/usr/bin/env python3
"""Build birth-origins.js — the birth-country micro-flag map for the landing pages.

Rule (John, 23 Dec 2026): show a flag beside a person's dates whenever their
birthplace is NOT in Australia. The map is derived from the FamilyArchive
itself (birth_place claims, birth-claim evidence, birth events, summaries),
so new people get a flag automatically and nothing is hand-maintained.

Output: landing/birth-origins.js  ->  window.BIRTH_ORIGINS = { "PER-0001": ["eng", "Born in England — Limehouse, Middlesex"], ... }
Also writes landing/birth-origins.json (same content) for inspection.

Run:  python3 tools/build_birth_origins.py
"""
import glob
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve()
ARCH = HERE.parents[2] / "FamilyArchive" / "archive"
OUT_JS = HERE.parents[1] / "birth-origins.js"
OUT_JSON = HERE.parents[1] / "birth-origins.json"

AU_PAT = re.compile(
    r"\b(Australia|Queensland|Qld|New South Wales|NSW|Victoria|Tasmania|"
    r"South Australia|Western Australia|Brisbane|Hughenden|Muttaburra|"
    r"Rockhampton|Emerald|Comet|Banana|Prairie|Charters Towers|Townsville|"
    r"Roma|Springsure|Bowen|Winton|Cardwell|Ipswich \(Qld\))\b"
)

# Ordered: specific countries first; each entry (code, country label, regex)
COUNTRIES = [
    ("nz", "New Zealand", r"\b(New Zealand|Auckland|Hokianga|Waima|Christchurch|Dunedin)\b"),
    ("sct", "Scotland", r"\b(Scotland|Scots|Leith|Glasgow|Edinburgh|Aberdeen)\b"),
    ("wal", "Wales", r"\b(Wales|Welsh|Monmouthshire|Pontypool|Trevethin|Glamorgan|Cardiff|Swansea|Merthyr)\b"),
    ("ie", "Ireland", r"\b(Ireland|Irish|Kilkenny|Cork|Kerry|Dublin|Limerick|Tipperary|Waterford|Galway|Johnswell|Cashel)\b"),
    ("de", "Germany", r"\b(Germany|German|Brandenburg|Prussia|Preußen|Preussen|Uckermark|Melzow|Briest|Fergitz|"
                     r"Gerswalde|Templin|Angerm\u00fcnde|Angermunde|Neuhof|Pomerania|Pommern|Blankenburg)\b"),
    ("us", "the United States", r"\b(United States|USA|U\.S\.|America)\b"),
    ("eng", "England", r"\b(England|English|Kent|Lancashire|Middlesex|Limehouse|Surrey|Hertfordshire|Berkshire|"
                       r"Birmingham|Warwickshire|Staffordshire|Herts|"
                       r"Suffolk|London|Chatham|Brompton|Finchampstead|Orpington|Cudham|Bermondsey|Aldbury|"
                       r"Berkhamsted|Hampstead|Woolwich|Hertford|Bromley|Stepney|Poplar|Chester|Yorkshire)\b"),
]
COMPILED = [(code, name, re.compile(pat)) for code, name, pat in COUNTRIES]

# People whose birthplace is not in the archive (chart-only nodes on index.html, or a
# birthplace known from the family record rather than a claim). Keep this list tiny.
MANUAL = {
    "REF-027": ["us", "Born in the United States"],
    "REF-025": ["us", "Born in the United States"],
    "PER-0027": ["us", "Born in the United States"],
    "PER-0030": ["us", "Born in the United States"],
}

# No flag: birth country unknown (a death place elsewhere must not be read as a birthplace).
# PER-0086 Thomas Cassidy (DEC-0032) — birthplace unknown; summary names Ireland only as a death place.
NO_FLAG = {"PER-0086"}

# Phrases never wanted in a tooltip place label
NOISE = re.compile(r"(\*+|\bprobable\b|\bpossible\b|\bconfirmed\b|per the|compiled tree|\[|S\d{3})", re.I)


def load_pattern(sub, prefix):
    return {pathlib.Path(f).name[:8]: json.load(open(f)) for f in glob.glob(str(ARCH / sub / f"{prefix}-*.json"))}


CLAIMS = load_pattern("claims", "CLM")
EVENTS = load_pattern("events", "EVT")
PERSONS = load_pattern("persons", "PER")


def clean(text):
    t = str(text or "")
    t = t.replace("**", " ")
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def texts_for(pid):
    """Ordered birthplace evidence for one person: most explicit first."""
    out = []
    own = [c for c in CLAIMS.values() if c.get("subject") == pid]
    for pred in ("birth_place", "birth_registration", "birth"):
        for c in own:
            if c.get("predicate") == pred:
                val = clean(c.get("value"))
                if val:
                    out.append(("claim:" + pred, val))
                for ev in (c.get("source_evidence") or []):
                    says = clean(ev.get("says"))
                    if says:
                        out.append(("claim:" + pred, says))
    for e in EVENTS.values():
        if e.get("event_type") in ("birth", "baptism") and pid in (e.get("participant_ids") or []):
            loc = clean(e.get("location"))
            if loc and "(" not in loc[:1]:
                out.append(("event", loc))
            notes = clean(e.get("research_notes"))
            if notes:
                out.append(("event", notes))
    p = PERSONS.get(pid) or {}
    for field in ("summary",):
        val = clean(p.get(field))
        if val:
            out.append(("person:" + field, val))
    return out


def classify(text):
    if not text:
        return None
    if AU_PAT.search(text):
        return ("au", "Australia")
    best = None
    for code, name, pat in COMPILED:
        m = pat.search(text)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), code, name)
    if best:
        return (best[1], best[2])
    return None


def place_phrase(text, country_name):
    """Pull a short place phrase out of a birthplace sentence, or return ''."""
    t = text
    t = re.sub(r"\s*\([^)]*\)", "", t)          # drop parentheticals (confidence, citations)
    t = re.sub(r"^\s*(c\.\s*)?\d{4}(-\d{2}(-\d{2})?)?\s*[,;]?\s*", "", t)
    t = re.sub(r"^\s*(about|born|baptised|baptized)\s+", "", t, flags=re.I)
    t = re.sub(r"^\s*(born\s+|b\.\s*)\d{1,2}\s+\w+\s+\d{4}\s*,?\s*", "", t, flags=re.I)
    t = re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s*[,;]?\s*", "", t)
    t = re.sub(r"^\s*(Q\d\s+\d{4}|\d{4}\/\d{4})\s*[,;]?\s*", "", t)
    t = re.sub(r"^\s*(born|b\.)\s+", "", t, flags=re.I)
    t = t.split("(**")[0]
    parts = [p.strip(" .;") for p in t.split(";")]
    keep = []
    for p in parts:
        if not p:
            continue
        if NOISE.search(p) and keep:
            break
        keep.append(p)
        if len("; ".join(keep)) > 55:
            break
    phrase = "; ".join(keep)
    phrase = re.sub(r"\s*\([^)]*\)", "", phrase).strip(" ,;.")
    phrase = re.sub(r"^(the\s+)?(place of birth|birthplace)\s*[:\-]?\s*", "", phrase, flags=re.I)
    # drop trailing country name already in the label
    phrase = re.sub(r",?\s*\b" + re.escape(country_name.lstrip("the ")) + r"\b\.?$", "", phrase, flags=re.I).strip(" ,;.")
    if len(phrase) > 60:
        phrase = ""
    return phrase


def origin_for(pid):
    """Return (code, label) or ('au', None) or (None, None)."""
    for kind, text in texts_for(pid):
        hit = classify(text)
        if not hit:
            continue
        code, country = hit
        if code == "au":
            return ("au", None)
        place = place_phrase(text, country) if kind not in ("person:summary", "person:research_notes") else ""
        label = f"Born in {country}" + (f" — {place}" if place else "")
        return (code, label)
    return (None, None)


def main():
    out, skipped, aussie, unknown = {}, [], [], []
    for pid in sorted(PERSONS):
        if pid in NO_FLAG:
            unknown.append(pid)
            continue
        code, label = origin_for(pid)
        if code == "au":
            aussie.append(pid)
        elif code:
            out[pid] = [code, label]
        else:
            unknown.append(pid)
    out.update(MANUAL)
    body = json.dumps(out, indent=2, ensure_ascii=False, sort_keys=True)
    OUT_JSON.write_text(body + "\n")
    OUT_JS.write_text(
        "/* GENERATED by tools/build_birth_origins.py from FamilyArchive birthplaces — do not edit by hand.\n"
        "   Flags every person whose birthplace is not in Australia. */\n"
        "window.BIRTH_ORIGINS = " + json.dumps(out, ensure_ascii=False, sort_keys=True) + ";\n"
    )
    print(f"wrote {OUT_JS.name}: {len(out)} flagged, {len(aussie)} Australian (no flag), {len(unknown)} unknown birthplace")
    by_code = {}
    for pid, (code, lbl) in out.items():
        by_code.setdefault(code, []).append(pid)
    print({k: len(v) for k, v in by_code.items()})
    for pid in sorted(out):
        nm = (PERSONS.get(pid) or {}).get("primary_name", "(chart node)")[:34]
        print(" ", pid, nm.ljust(34), out[pid][0], out[pid][1])
    if unknown:
        print("unknown:", ", ".join(unknown))


if __name__ == "__main__":
    main()
