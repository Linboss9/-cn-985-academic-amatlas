"""Validate independent data-only batches; explicitly apply reviewed ones to canonical.
This tool never fetches URLs, executes contributor code or publishes a site.
"""
import argparse
import copy
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from atlas_storage import load_atlas, strict_json, write_atlas
from build import validate, department_tables

FORMAT = "academic-atlas-contribution-v1"
MAX_BATCH_BYTES = 4 * 1024 * 1024
ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,127}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PRIVATE_KEYS = {"email_address", "phone_number", "mobile_number", "office_address", "birth", "dob", "family_members", "father", "mother", "email", "emails", "phone", "mobile", "telephone", "address",
                "home_address", "birthday", "birth_date", "birthplace",
                "family", "parents", "id_number", "personal_phone", "contact"}
REQUIRED = {"format","batch_id","school_id","retrieved_at","base_commit",
            "selection","metrics","org_units","people","revisions"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(person):
    return hashlib.sha256(json.dumps(person, ensure_ascii=False, sort_keys=True,
                        separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def safe_url(value):
    if not isinstance(value, str) or any(c.isspace() for c in value):
        return False
    try:
        u = urlsplit(value)
        return u.scheme in ("http", "https") and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False


def check_privacy(value):
    if isinstance(value, dict):
        for k, v in value.items():
            require(k.lower() not in PRIVATE_KEYS, "Prohibited personal field: " + k)
            check_privacy(v)
    elif isinstance(value, list):
        for v in value:
            check_privacy(v)
    elif isinstance(value, str):
        require(not EMAIL.search(value), "Unnecessary email in batch")


def check_person(p, school):
    require(isinstance(p, dict) and p.get("school_id") == school, "Person school mismatch")
    require(isinstance(p.get("person_id"), str) and ID.fullmatch(p["person_id"]), "Invalid person ID")
    require(isinstance(p.get("name"), str) and p["name"].strip(), "Missing name")
    require(safe_url(p.get("official_url")), "Official profile URL required")
    require(p.get("detail_count_eligible") is True and p.get("fields_complete") is False,
            "Only reviewed partial detailed profiles in v1")
    require(p.get("profile_status") == "partial_professional_source_checked",
            "Unreviewed candidate or unexpected status")
    require(isinstance(p.get("sources"), list) and p["sources"], "Missing evidence sources")
    src = {}
    for s in p["sources"]:
        require(isinstance(s, dict) and isinstance(s.get("id"), str) and
                s["id"] not in src and safe_url(s.get("url")), "Bad/duplicate source")
        require(s.get("title") and s.get("evidence_status") and s.get("retrieved_at"),
                "Source title, verification state and retrieval date required")
        src[s["id"]] = s["url"]
    for field in ("education","appointments","mentors","publications","academic_honors",
                  "teaching","committee_members","research_collaborators","project_guidance"):
        collection = p.get(field) or []
        require(isinstance(collection, list), "Expected list: " + field)
        for row in collection:
            require(isinstance(row, dict) and row.get("source_id") in src and
                    src[row["source_id"]] == row.get("source_url"),
                    "Source mismatch: " + p["person_id"] + "/" + field)
    check_privacy(p)


def read_batch(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_BATCH_BYTES,
            "Batch must be a bounded regular JSON file")
    b = strict_json(path.read_bytes())
    require(isinstance(b, dict) and set(b) == REQUIRED and b["format"] == FORMAT,
            "Unsupported batch shape")
    require(isinstance(b["batch_id"], str) and ID.fullmatch(b["batch_id"]) and
            path.name == b["batch_id"] + ".json", "Filename/batch ID mismatch")
    require(isinstance(b["school_id"], str) and ID.fullmatch(b["school_id"]), "Invalid school ID")
    require(isinstance(b["base_commit"], str) and re.fullmatch("[0-9a-f]{40}", b["base_commit"]),
            "Invalid base commit")
    dt.date.fromisoformat(b["retrieved_at"])
    require(isinstance(b["selection"], str) and b["selection"].strip(), "Missing selection")
    require(isinstance(b["metrics"], dict) and set(b["metrics"]) ==
            {"minutes","discovered","reviewed","pending"}, "Invalid batch metrics")
    require(all(type(v) is int and v >= 0 for v in b["metrics"].values()), "Invalid metric value")
    for field in ("org_units","people","revisions"):
        require(isinstance(b[field], list), "Expected list " + field)
    n = len(b["people"]) + len(b["revisions"])
    require(1 <= n <= 50 and len(b["org_units"]) <= 50, "Require 1–50 records per batch")
    check_privacy(b)
    return b


def stage(atlas, batch, *, reviewed_distinct=()):
    """Pure copy-on-validate: existing atlas is not mutated on failure."""
    a = copy.deepcopy(atlas)
    b = batch
    school = b["school_id"]
    require(school in {x["id"] for x in a["institutions"]}, "Unknown school")
    require(b["batch_id"] not in {x["batch_id"] for x in a["profile_batches"]},
            "Already imported batch ID")
    existing = {p["person_id"]: p for p in a["people"]}
    pending = {p["person_id"] for p in a.get("pending_people", [])}
    # Maintainer-only, out-of-band exact record-pair decisions. Never read them
    # from a contributor batch. A changed record or additional collision needs
    # renewed review, and unreviewed names remain blocked.
    names = {}
    for p in a["people"]:
        names.setdefault(p["name"].strip(), []).append(p)
    decisions = set(reviewed_distinct)
    orgs = {o["id"]: o for o in a["org_units"]}
    for o in b["org_units"]:
        require(isinstance(o, dict) and o.get("school_id")==school and
                isinstance(o.get("id"),str) and o["id"].startswith(school+"-") and
                ID.fullmatch(o["id"]) and safe_url(o.get("source_url")), "Invalid organization")
        if o["id"] in orgs:
            require(orgs[o["id"]] == o, "Organization conflict")
        else:
            a["org_units"].append(o)
            orgs[o["id"]] = o
    touched = set()
    sources = set()
    departments = set()
    for p in b["people"]:
        check_person(p, school)
        pid = p["person_id"]
        require(pid not in existing and pid not in pending and pid not in touched, "Existing/pending ID: "+pid)
        collisions = names.get(p["name"].strip(), [])
        require(all((pid, digest(p), q["person_id"], digest(q)) in decisions
                    for q in collisions),
                "Same-name candidate requires manual resolution: "+pid)
        require(p.get("data_batch_id") == b["batch_id"], "Data batch ID mismatch")
        a["people"].append(p)
        touched.add(pid)
        names.setdefault(p["name"].strip(), []).append(p)
        departments.add(p["department_id"])
        sources.update(s["url"] for s in p["sources"])
    for r in b["revisions"]:
        require(isinstance(r, dict) and set(r) == {"person_id","expected_sha256","replacement","reason"},
                "Bad revision shape")
        pid = r["person_id"]
        require(pid in existing and pid not in touched, "Missing or duplicate revision target")
        old = existing[pid]
        require(old["school_id"] == school and isinstance(r["expected_sha256"],str)
                and SHA.fullmatch(r["expected_sha256"]) and digest(old)==r["expected_sha256"],
                "Stale revision; refresh exact current record")
        p = r["replacement"]
        check_person(p, school)
        require(p["person_id"]==pid and p["name"]==old["name"] and
                p["department_id"]==old["department_id"], "Identity/department transfer requires separate review")
        require(p.get("data_batch_id")==old.get("data_batch_id"), "Preserve original record batch ID")
        require(isinstance(r["reason"],str) and r["reason"].strip(), "Revision reason required")
        require(all(s in p["sources"] for s in old["sources"]), "Revision must preserve previous source evidence")
        for field in ("education","appointments","mentors","publications","academic_honors"):
            require(len(p.get(field, [])) >= len(old.get(field, [])), "Removing recorded facts requires separate review")
        for i, row in enumerate(a["people"]):
            if row["person_id"] == pid:
                a["people"][i] = p
                break
        touched.add(pid)
        departments.add(p["department_id"])
        sources.update(s["url"] for s in p["sources"])
    a["profile_batches"].append({"batch_id":b["batch_id"],"school_id":school,
        "people_count":len(b["people"]),"fields_complete":False,"coverage_complete":False,
        "complete_profiles":False,"retrieved_at":b["retrieved_at"],"selection":b["selection"],
        "source_urls":sorted(sources)})
    a["updated_at"] = max(a["updated_at"], b["retrieved_at"])
    require(validate(a) is True, "Canonical validation failed")
    for dep in departments:
        rows = [p for p in a["people"] if p["school_id"]==school and p["department_id"]==dep]
        department_tables(rows, a["updated_at"], a["institutions"])
    return a, {"added":len(b["people"]),"revised":len(b["revisions"]),
               "total":len(a["people"]),"departments":sorted(departments)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("batch", type=Path)
    ap.add_argument("--atlas",type=Path,default=Path("data/atlas.json"))
    ap.add_argument("--apply",action="store_true",help="Only after independent review, in isolated maintainer checkout")
    args = ap.parse_args()
    b = read_batch(args.batch)
    a = load_atlas(args.atlas)
    result, report = stage(a,b)
    if args.apply:
        require(load_atlas(args.atlas)==a, "Canonical changed during validation")
        write_atlas(args.atlas,result)
    print(json.dumps({"mode":"applied-local" if args.apply else "dry-run",**report},ensure_ascii=False))


if __name__=="__main__":
    main()
