#!/usr/bin/env python3
"""Build-time privacy lock for living relatives on family archive sites.

Default policy ("first_name_photo"):
  Every living person (or person with no recorded death born after 1916, or
  unknown living status) shows ONLY:
    - first name (no surname, middle name, maiden name, or nickname)
    - profile picture (if an approved site photo exists; otherwise silhouette)
    - position in the tree

  All other details are stripped: dates, years, ages, places, marriage dates,
  notes, summaries, events, claims, sources, name variants, and comments
  such as "Nil issue".

Administrator overrides live in tools/privacy_unlocks.json:
  - "first_name_photo" : default — first name + approved photo + tree position only
  - "locked"           : initial only + silhouette (used for minors / under-18)
  - "name_only"        : first name only + silhouette, all details stripped
  - "public"           : explicitly approved for public display

CLI usage:
  python3 tools/privacy_lock.py status
  python3 tools/privacy_lock.py check
  python3 tools/privacy_lock.py unlock <ID> --level first_name_photo|name_only|public --reason "..." [--rebuild]
  python3 tools/privacy_lock.py lock <ID> --reason "Under 18" [--rebuild]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
LANDING_DIR = TOOLS_DIR.parent
DEFAULT_UNLOCKS_PATH = TOOLS_DIR / "privacy_unlocks.json"
EXPLORER_JSON = LANDING_DIR / "explorer-data.json"

DEFAULT_LEVEL = "first_name_photo"
VALID_LEVELS = ("first_name_photo", "locked", "name_only", "public")

_DEATH_SPAN_RE = re.compile(r"(?:–|—|-)\s*(?:1\d{3}|20\d{2})\b")
_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_PRE_1917_YEAR_RE = re.compile(r"\b(?:1[4-8]\d{2}|190\d|191[0-6])\b")
_UNSAFE_PHOTO_RE = re.compile(
    r"(?:heaton|marenco|decourcey|de-courcey|alloway|schneck|basic|schenk|trafford|english|wiezel|mason|norman|blowes|cohen|cerutti|tetz|wallace|hodson|nelson|alexander|williams|taylor|connor|james-dean|school|album|library/|files/|restored|\b(?:19|20)\d{2}\b)",
    re.I,
)
_RESTRICTED_STR_KEYS = (
    "birth",
    "death",
    "birth_place",
    "death_place",
    "lifespan",
    "age",
    "marriage",
    "marriage_date",
    "notes",
    "summary",
    "certainty",
    "photo_note",
    "photo_source",
    "comment",
    "bio",
    "occupation",
    "relation_note",
)
_RESTRICTED_NONE_KEYS = (
    "birth_year",
    "death_year",
)
_RESTRICTED_LIST_KEYS = (
    "variants",
    "events",
    "claims",
    "sources",
    "source_ids",
    "tags",
    "badges",
    "places",
    "place_ids",
)


def load_unlocks(path: Path | None = None) -> dict:
    p = Path(path) if path else DEFAULT_UNLOCKS_PATH
    if not p.is_file():
        return {"_policy": {"default_living": DEFAULT_LEVEL}, "unlocks": {}}
    data = json.loads(p.read_text(encoding="utf-8"))
    if "unlocks" not in data or not isinstance(data["unlocks"], dict):
        data["unlocks"] = {}
    return data


def save_unlocks(data: dict, path: Path | None = None) -> None:
    p = Path(path) if path else DEFAULT_UNLOCKS_PATH
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def get_default_level(unlocks_data: dict) -> str:
    lvl = (unlocks_data.get("_policy") or {}).get("default_living", DEFAULT_LEVEL)
    if lvl not in VALID_LEVELS:
        raise ValueError(f"Invalid default_living privacy level {lvl!r}")
    return lvl


def get_level(pid: str, unlocks_data: dict) -> str:
    entry = (unlocks_data.get("unlocks") or {}).get(pid)
    if not entry:
        return get_default_level(unlocks_data)
    lvl = entry.get("level", get_default_level(unlocks_data))
    if lvl not in VALID_LEVELS:
        raise ValueError(f"Invalid privacy level {lvl!r} for {pid} (must be one of {VALID_LEVELS})")
    return lvl


def first_initial(name: str) -> str:
    s = (name or "").strip()
    if not s:
        return "?"
    for ch in s:
        if ch.isalpha():
            return ch.upper()
    return s[0].upper()


def extract_first_name(name: str) -> str:
    """Return strictly the first name (single token, no surnames, middle names, or nicknames)."""
    s = (name or "").strip()
    if not s:
        return "?"
    # Remove parentheticals and quoted nicknames
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r'["“”\'‘’][^"“”\'‘’]*["“”\'‘’]', " ", s)
    parts = [tok.strip(".,;:-–—") for tok in s.split() if tok.strip(".,;:-–—")]
    if not parts:
        return first_initial(name)
    return parts[0]


def has_confirmed_death(p: dict) -> bool:
    if p.get("death_year"):
        return True
    if str(p.get("death") or "").strip():
        return True
    lifespan = str(p.get("lifespan") or "")
    if _DEATH_SPAN_RE.search(lifespan):
        return True
    if re.search(r"\bdied\b", lifespan, re.I):
        return True
    return False


def is_living_person(pid: str, p: dict) -> bool:
    """True for anyone living, or with no confirmed death and born > 1916 or unknown status."""
    if p.get("living") is True:
        return True
    if has_confirmed_death(p):
        return False

    by = p.get("birth_year")
    if isinstance(by, int) and by > 1916:
        return True
    # Check birth string for year > 1916
    bstr = str(p.get("birth") or "")
    m = _YEAR_RE.search(bstr)
    if m and int(m.group(0)) > 1916:
        return True

    below_main = (
        bool(p.get("is_descendant"))
        or p.get("line") == "descendant"
        or pid.startswith(("REF-", "CHART-"))
    )
    if below_main:
        return True

    if p.get("living") is False:
        return False

    ls = str(p.get("living_status") or "").lower()
    if ls == "living":
        return True
    if ls == "unknown":
        # Unknown status with no pre-1917 anchor year is treated as living
        blob = " ".join(str(p.get(k) or "") for k in ("birth", "lifespan", "summary", "notes"))
        if not _PRE_1917_YEAR_RE.search(blob):
            return True

    return False


def redact_card(
    pid: str,
    name: str,
    years: str,
    img: str | None,
    unlocks_data: dict,
    *,
    is_living: bool = True,
) -> tuple[str, str, str | None]:
    """Apply privacy lock to an HTML card (e.g. landing page descendant/sibling card)."""
    if not is_living:
        return name, years, img
    lvl = get_level(pid, unlocks_data)
    if lvl == "public":
        return name, years, img
    if lvl == "first_name_photo":
        return extract_first_name(name), "", img
    if lvl == "name_only":
        return extract_first_name(name), "", None
    return first_initial(name), "", None


def _strip_person_details(p: dict, lvl: str) -> None:
    if lvl == "public":
        p["privacy_level"] = "public"
        return

    raw_name = p.get("name") or p.get("short_name") or ""
    if lvl == "locked":
        clean_name = first_initial(raw_name)
    else:
        clean_name = extract_first_name(raw_name)

    p["name"] = clean_name
    if "short_name" in p:
        p["short_name"] = clean_name
    if "short" in p:
        p["short"] = clean_name

    for k in _RESTRICTED_STR_KEYS:
        if k in p:
            p[k] = "" if isinstance(p[k], str) else None
    for k in _RESTRICTED_NONE_KEYS:
        if k in p:
            p[k] = None
    for k in _RESTRICTED_LIST_KEYS:
        if k in p:
            p[k] = []

    if lvl in ("locked", "name_only"):
        for k in ("photo", "avatar", "thumb"):
            if k in p:
                p[k] = None

    p["living"] = True
    p["privacy_level"] = lvl


def _sanitize_spouse_field(spouse_val, living_levels: dict[str, str], unlocks_data: dict):
    """Sanitize a descendant node's spouse field (dict or string)."""
    if not spouse_val:
        return spouse_val
    if isinstance(spouse_val, dict):
        sid = spouse_val.get("id") or ""
        s_is_living = sid in living_levels or spouse_val.get("living") is True or not has_confirmed_death(spouse_val)
        if s_is_living:
            slvl = living_levels.get(sid) or get_level(sid, unlocks_data)
            if slvl == "locked":
                nm = first_initial(spouse_val.get("name") or "")
                out = {"name": nm, "living": True, "privacy_level": "locked"}
                if sid:
                    out["id"] = sid
                return out
            elif slvl in ("first_name_photo", "name_only"):
                nm = extract_first_name(spouse_val.get("name") or "")
                out = {"name": nm, "living": True, "privacy_level": slvl}
                if sid:
                    out["id"] = sid
                if slvl == "first_name_photo" and spouse_val.get("avatar"):
                    out["avatar"] = spouse_val["avatar"]
                if slvl == "first_name_photo" and spouse_val.get("photo"):
                    out["photo"] = spouse_val["photo"]
                return out
        else:
            # Deceased spouse of a living person: strip marriage date if present
            cleaned = dict(spouse_val)
            for mk in ("marriage", "marriage_date", "m"):
                if mk in cleaned:
                    cleaned[mk] = ""
            return cleaned
    elif isinstance(spouse_val, str):
        # Strip marriage dates like "(m. 1985)" or "m. 1985 ·" and reduce to first name
        s = re.sub(r"\(?\bm\.?\s*(?:\d{1,2}\s+[A-Za-z]+\s+)?\d{4}\)?", "", spouse_val)
        s = re.sub(r"[·•|].*$", "", s).strip(" ,;-–—")
        return extract_first_name(s) if s else ""
    return spouse_val


def _strip_descendant_nodes(nodes: list, living_levels: dict[str, str], unlocks_data: dict) -> None:
    for n in nodes:
        nid = n.get("id") or ""
        lvl = living_levels.get(nid)
        if lvl and lvl != "public":
            raw = n.get("name") or n.get("short") or ""
            clean = first_initial(raw) if lvl == "locked" else extract_first_name(raw)
            n["name"] = clean
            if "short" in n:
                n["short"] = clean
            if "lifespan" in n:
                n["lifespan"] = ""
            for k in ("birth", "death", "notes", "summary", "marriage", "marriage_date", "comment"):
                if k in n:
                    n[k] = ""
            if lvl in ("locked", "name_only"):
                if "avatar" in n:
                    n["avatar"] = None
                if "photo" in n:
                    n["photo"] = None
            if "spouse" in n and n["spouse"]:
                n["spouse"] = _sanitize_spouse_field(n["spouse"], living_levels, unlocks_data)
            if "spouses" in n and isinstance(n["spouses"], list):
                n["spouses"] = [_sanitize_spouse_field(sp, living_levels, unlocks_data) for sp in n["spouses"]]
        else:
            # Deceased descendant node: still sanitize any living spouse (remove marriage date to living spouse)
            if "spouse" in n and n["spouse"]:
                sp = n["spouse"]
                if isinstance(sp, dict):
                    sid = sp.get("id") or ""
                    if sid in living_levels or sp.get("living") is True:
                        n["spouse"] = _sanitize_spouse_field(sp, living_levels, unlocks_data)
        _strip_descendant_nodes(n.get("children") or [], living_levels, unlocks_data)
        _strip_descendant_nodes(n.get("stepchildren") or [], living_levels, unlocks_data)


def apply_privacy_lock(
    payload: dict,
    unlocks_path: Path | None = None,
    *,
    site_name: str = "",
) -> dict:
    """Enforce privacy policy on all living people in payload and verify zero leaks."""
    unlocks_data = load_unlocks(unlocks_path)
    persons = payload.get("persons") or {}
    counts = {
        "living_total": 0,
        "first_name_photo": 0,
        "locked": 0,
        "name_only": 0,
        "public": 0,
    }
    living_levels: dict[str, str] = {}

    for pid, p in persons.items():
        if not is_living_person(pid, p):
            continue
        lvl = get_level(pid, unlocks_data)
        living_levels[pid] = lvl
        counts["living_total"] += 1
        counts[lvl] += 1
        _strip_person_details(p, lvl)

    if isinstance(payload.get("descendants"), list):
        _strip_descendant_nodes(payload["descendants"], living_levels, unlocks_data)

    leaks = verify_privacy_lock(payload, unlocks_data)
    if leaks:
        label = f" ({site_name})" if site_name else ""
        raise RuntimeError(f"Privacy lock verification FAILED{label}:\n  - " + "\n  - ".join(leaks))

    return counts


def _check_photo_path(pid: str, photo_val: str | None) -> list[str]:
    if not photo_val:
        return []
    if _UNSAFE_PHOTO_RE.search(str(photo_val)):
        return [f"{pid} has unsafe photo filename/path {photo_val!r} (reveals surname/middle name/school/age/album path)"]
    return []


def verify_privacy_lock(payload: dict, unlocks_data: dict) -> list[str]:
    """Return list of privacy violation strings (empty = clean)."""
    leaks: list[str] = []
    persons = payload.get("persons") or {}
    living_levels: dict[str, str] = {}

    for pid, p in persons.items():
        if not is_living_person(pid, p):
            continue
        lvl = get_level(pid, unlocks_data)
        living_levels[pid] = lvl
        if lvl == "public":
            continue

        name = str(p.get("name") or "").strip()
        if lvl == "locked":
            if not name or len(name) > 2 or " " in name:
                leaks.append(f"{pid} is locked (minor) but has name {name!r}")
            if p.get("photo") or p.get("avatar") or p.get("thumb"):
                leaks.append(f"{pid} is locked (minor) but has photo/avatar")
        elif lvl in ("first_name_photo", "name_only"):
            if not name or " " in name or any(ch in name for ch in '()"“”\'‘’'):
                leaks.append(f"{pid} ({lvl}) must be first name only, got {name!r}")
            if lvl == "name_only" and (p.get("photo") or p.get("avatar") or p.get("thumb")):
                leaks.append(f"{pid} is name_only but has photo/avatar")
            if lvl == "first_name_photo":
                for pk in ("photo", "avatar", "thumb"):
                    leaks.extend(_check_photo_path(pid, p.get(pk)))

        for k in _RESTRICTED_STR_KEYS:
            val = p.get(k)
            if val is not None and str(val).strip():
                leaks.append(f"{pid} ({lvl}) leaks restricted field {k}={val!r}")
        for k in _RESTRICTED_NONE_KEYS:
            if p.get(k) is not None:
                leaks.append(f"{pid} ({lvl}) leaks restricted field {k}={p.get(k)!r}")
        for k in _RESTRICTED_LIST_KEYS:
            val = p.get(k)
            if val:
                leaks.append(f"{pid} ({lvl}) leaks non-empty list {k} ({len(val)} items)")

        # Check all string fields for years or 'Nil issue'
        for k, v in p.items():
            if k in ("id", "privacy_level", "line", "sex", "photo", "avatar", "thumb"):
                continue
            if isinstance(v, str) and v:
                if _YEAR_RE.search(v):
                    leaks.append(f"{pid} ({lvl}) leaks year in {k}={v!r}")
                if re.search(r"\bnil\s+issue\b", v, re.I):
                    leaks.append(f"{pid} ({lvl}) leaks 'Nil issue' in {k}={v!r}")

    def check_nodes(nodes: list) -> None:
        for n in nodes:
            nid = n.get("id") or ""
            lvl = living_levels.get(nid)
            if lvl and lvl != "public":
                nm = str(n.get("name") or "").strip()
                if lvl == "locked":
                    if not nm or len(nm) > 2 or " " in nm:
                        leaks.append(f"descendants node {nid} is locked but has name {nm!r}")
                    if n.get("avatar") or n.get("photo"):
                        leaks.append(f"descendants node {nid} is locked but has avatar/photo")
                else:
                    if not nm or " " in nm or any(ch in nm for ch in '()"“”\'‘’'):
                        leaks.append(f"descendants node {nid} ({lvl}) must be first name only, got {nm!r}")
                    if lvl == "first_name_photo":
                        leaks.extend(_check_photo_path(f"descendants:{nid}", n.get("avatar")))
                        leaks.extend(_check_photo_path(f"descendants:{nid}", n.get("photo")))
                if n.get("lifespan") or n.get("birth") or n.get("notes") or n.get("marriage"):
                    leaks.append(f"descendants node {nid} ({lvl}) leaks lifespan/birth/notes/marriage")
                sp = n.get("spouse")
                if isinstance(sp, str) and sp:
                    if " " in sp.strip() or _YEAR_RE.search(sp):
                        leaks.append(f"descendants node {nid} ({lvl}) spouse leaks full name/year: {sp!r}")
                elif isinstance(sp, dict):
                    snm = str(sp.get("name") or "").strip()
                    if sp.get("living") and (" " in snm or sp.get("marriage") or _YEAR_RE.search(json.dumps(sp))):
                        leaks.append(f"descendants node {nid} living spouse leaks details: {sp!r}")
            check_nodes(n.get("children") or [])
            check_nodes(n.get("stepchildren") or [])

    if isinstance(payload.get("descendants"), list):
        check_nodes(payload["descendants"])

    return leaks


def _run_rebuild() -> None:
    """Detect and run this site's rebuild scripts."""
    cmds = []
    if (TOOLS_DIR / "build_explorer_from_handoff.py").is_file():
        cmds.append([sys.executable, str(TOOLS_DIR / "build_explorer_from_handoff.py")])
        if (TOOLS_DIR / "build_genealib.py").is_file():
            cmds.append([sys.executable, str(TOOLS_DIR / "build_genealib.py")])
    elif (TOOLS_DIR / "build_explorer_data.py").is_file():
        cmds.append([sys.executable, str(TOOLS_DIR / "build_explorer_data.py")])
        if (TOOLS_DIR / "build_landing.py").is_file():
            cmds.append([sys.executable, str(TOOLS_DIR / "build_landing.py")])
    for cmd in cmds:
        print(f"Running: {' '.join(cmd)}")
        subprocess.run(cmd, check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Manage build-time living-person privacy locks.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show privacy level for all living people in explorer-data.json")
    sub.add_parser("check", help="Verify explorer-data.json against privacy_unlocks.json (exit 1 on leak)")

    p_un = sub.add_parser("unlock", help="Set a living person's privacy level")
    p_un.add_argument("person_id", help="Person ID (e.g. REF-025, CHART-JOHN, june)")
    p_un.add_argument("--level", choices=VALID_LEVELS, default=DEFAULT_LEVEL)
    p_un.add_argument("--name", default="", help="Optional human label for readability")
    p_un.add_argument("--reason", default="Administrator setting", help="Reason / consent note")
    p_un.add_argument("--rebuild", action="store_true", help="Rebuild site outputs immediately")

    p_lk = sub.add_parser("lock", help="Lock a living person to initial + silhouette (e.g. under 18)")
    p_lk.add_argument("person_id", help="Person ID to lock")
    p_lk.add_argument("--reason", default="Locked (minor / pending approval)", help="Reason")
    p_lk.add_argument("--rebuild", action="store_true", help="Rebuild site outputs immediately")

    args = ap.parse_args()
    unlocks = load_unlocks()

    if args.cmd == "unlock":
        if args.level == get_default_level(unlocks):
            unlocks["unlocks"].pop(args.person_id, None)
        else:
            entry = {"level": args.level, "reason": args.reason}
            if args.name:
                entry["name"] = args.name
            unlocks["unlocks"][args.person_id] = entry
        save_unlocks(unlocks)
        print(f"Set {args.person_id} -> {args.level} ({args.reason})")
        if args.rebuild:
            _run_rebuild()
        return 0

    if args.cmd == "lock":
        unlocks["unlocks"][args.person_id] = {"level": "locked", "reason": args.reason}
        save_unlocks(unlocks)
        print(f"Locked {args.person_id} -> locked ({args.reason})")
        if args.rebuild:
            _run_rebuild()
        return 0

    if not EXPLORER_JSON.is_file():
        print(f"ERROR: {EXPLORER_JSON} not found", file=sys.stderr)
        return 2
    payload = json.loads(EXPLORER_JSON.read_text(encoding="utf-8"))
    leaks = verify_privacy_lock(payload, unlocks)

    if args.cmd == "status":
        persons = payload.get("persons") or {}
        living_rows = []
        for pid, p in persons.items():
            if is_living_person(pid, p):
                lvl = get_level(pid, unlocks)
                living_rows.append((pid, lvl, p.get("name", ""), p.get("lifespan", ""), bool(p.get("photo") or p.get("avatar"))))
        print(f"Site: {LANDING_DIR} | Default: {get_default_level(unlocks)} | Living people: {len(living_rows)} | Overrides: {len(unlocks.get('unlocks', {}))}")
        for pid, lvl, nm, life, has_img in living_rows:
            print(f"  {pid:18s}  {lvl:16s}  name={nm!r:20s}  life={life!r:10s}  photo={has_img}")
        if leaks:
            print("\nLEAKS FOUND:")
            for lk in leaks:
                print(f"  - {lk}")
            return 1
        print("Privacy check: PASS (0 leaks)")
        return 0

    if args.cmd == "check":
        if leaks:
            for lk in leaks:
                print(f"LEAK: {lk}", file=sys.stderr)
            return 1
        print(f"Privacy check PASS (0 leaks) — {EXPLORER_JSON}")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
