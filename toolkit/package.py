#!/usr/bin/env python3
"""Build the upload-ready skill zip from toolkit/wraeclast-architect/.

    python3 -I toolkit/package.py            # writes toolkit/dist/wraeclast-architect-v<VERSION>.zip
    python3 -I toolkit/package.py OUT.zip    # or to this path
    python3 -I toolkit/package.py --notes    # print the top CHANGELOG entry (release notes) and exit

The zip holds one top folder, wraeclast-architect/ (the layout claude.ai expects when a skill is
uploaded), leaves out caches and is byte-for-byte reproducible: same source, same zip.
It refuses to build when the pinned version (wraeclast-architect/VERSION, the only version file), the CHANGELOG and SKILL.md disagree, or when the
hard-coded Credits (Sylvain Duval, Kevin Webb) or the copyright notice are missing.
"""
import base64, json, re, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "wraeclast-architect"
SRC = HERE / NAME
SKIP_DIRS = {"__pycache__", ".in_use", "backup-pre-v5"}
SKIP_FILES = {".DS_Store"}
STAMP = (2026, 1, 1, 0, 0, 0)
MAX_FILES = 200  # claude.ai refuses a skill upload with more files than this
PACK = "art"  # this folder ships as one art.json (path to base64), unpacked at run time by scripts/wa_art.py
ARCHIVES = (".zip", ".skill", ".gz", ".tgz", ".tar", ".7z", ".rar")  # claude.ai refuses an archive inside the zip


def add(z, name, data, method):
    info = zipfile.ZipInfo(name, STAMP)
    info.compress_type = method
    info.external_attr = 0o644 << 16
    z.writestr(info, data)


def check(version):
    errs = []
    top = re.search(r"^## v(\S+)", (SRC / "CHANGELOG.md").read_text(), re.M)
    if not top or top.group(1) != version:
        errs.append(f"CHANGELOG.md top entry is v{top.group(1) if top else '?'}, VERSION is {version}")
    if f"toolkit v{version}" not in (SRC / "SKILL.md").read_text():
        errs.append(f"SKILL.md description does not say toolkit v{version}")
    for f in ("scripts/wa_credits.py", "app_template/index.html"):
        t = (SRC / f).read_text()
        for must in ("Sylvain Duval", "Kevin Webb", "All rights reserved"):
            if must not in t:
                errs.append(f"{f}: missing {must!r}")
    if not (SRC / "scripts" / "wa_version.py").is_file():
        errs.append("scripts/wa_version.py (the version check) is missing")
    return errs


def notes(version):
    m = re.search(r"^## v%s\n(.*?)(?=^## v|\Z)" % re.escape(version), (SRC / "CHANGELOG.md").read_text(), re.M | re.S)
    return m.group(1).strip() if m else ""


def main(argv):
    version = (SRC / "VERSION").read_text().strip()
    errs = check(version)
    if errs:
        sys.exit("\n".join(errs))
    if argv[:1] == ["--notes"]:
        print(notes(version))
        return
    out = Path(argv[0]) if argv else HERE / "dist" / f"{NAME}-v{version}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    art = {}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(SRC.rglob("*")):
            rel = p.relative_to(SRC)
            if any(part in SKIP_DIRS for part in rel.parts) or p.name in SKIP_FILES or not p.is_file():
                continue
            if rel.parts[0] == PACK:
                art[rel.as_posix()] = base64.b64encode(p.read_bytes()).decode("ascii")
            else:
                add(z, f"{NAME}/{rel.as_posix()}", p.read_bytes(), zipfile.ZIP_DEFLATED)
        add(z, f"{NAME}/{PACK}.json", json.dumps(art, sort_keys=True).encode("ascii"), zipfile.ZIP_DEFLATED)
        count = len(z.namelist())
        nested = [n for n in z.namelist() if n.lower().endswith(ARCHIVES)]
    if nested:
        out.unlink()
        sys.exit(f"claude.ai refuses an archive inside the zip: {nested[0]}")
    if count > MAX_FILES:
        out.unlink()
        sys.exit(f"the zip holds {count} files; claude.ai accepts at most {MAX_FILES}")
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
