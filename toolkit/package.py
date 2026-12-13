#!/usr/bin/env python3
"""Build the upload-ready skill zip from toolkit/wraeclast-architect/.

    python3 -I toolkit/package.py            # writes toolkit/dist/wraeclast-architect-v<VERSION>.zip
    python3 -I toolkit/package.py OUT.zip    # or to this path

The zip holds one top folder, wraeclast-architect/ (the layout claude.ai expects when a skill is
uploaded), leaves out caches and is byte-for-byte reproducible: same source, same zip.
It refuses to build when the pinned version, the CHANGELOG and SKILL.md disagree, or when the
hard-coded Credits (Sylvain Duval, Kevin Webb) or the copyright notice are missing.
"""
import re, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "wraeclast-architect"
SRC = HERE / NAME
SKIP_DIRS = {"__pycache__", ".in_use", "backup-pre-v5"}
SKIP_FILES = {".DS_Store"}
STAMP = (2026, 1, 1, 0, 0, 0)


def check(version):
    errs = []
    top = re.search(r"^## v(\S+)", (SRC / "CHANGELOG.md").read_text(), re.M)
    if not top or top.group(1) != version:
        errs.append(f"CHANGELOG.md top entry is v{top.group(1) if top else '?'}, toolkit/VERSION is {version}")
    if f"toolkit v{version}" not in (SRC / "SKILL.md").read_text():
        errs.append(f"SKILL.md description does not say toolkit v{version}")
    for f in ("scripts/wa_credits.py", "app_template/index.html"):
        t = (SRC / f).read_text()
        for must in ("Sylvain Duval", "Kevin Webb", "All rights reserved"):
            if must not in t:
                errs.append(f"{f}: missing {must!r}")
    return errs


def main(argv):
    version = (HERE / "VERSION").read_text().strip()
    errs = check(version)
    if errs:
        sys.exit("\n".join(errs))
    out = Path(argv[0]) if argv else HERE / "dist" / f"{NAME}-v{version}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(SRC.rglob("*")):
            rel = p.relative_to(SRC)
            if any(part in SKIP_DIRS for part in rel.parts) or p.name in SKIP_FILES or not p.is_file():
                continue
            info = zipfile.ZipInfo(f"{NAME}/{rel.as_posix()}", STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
