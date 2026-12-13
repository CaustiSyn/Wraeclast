#!/usr/bin/env python3
"""Check this skill's version against the newest one published in the Wraeclast repository.

    python3 -I scripts/wa_version.py              # one short report; prints nothing on a network failure
    python3 -I scripts/wa_version.py --json       # the same as JSON
    python3 -I scripts/wa_version.py --download OUT_DIR    # fetch the newest release zip into OUT_DIR (for upload in claude.ai)
    python3 -I scripts/wa_version.py --install SKILL_DIR   # Claude Code only: replace SKILL_DIR with the newest release
                                                           # (keeps a backup next to it). Only after the user said yes.

Privacy and safety
- Only plain GET requests to fixed public URLs of the CaustiSyn/Wraeclast repository (raw.githubusercontent.com, then
  the GitHub Pages mirror). Nothing about the user, the build or the conversation is sent: no query string, no cookies,
  a generic User-Agent.
- Short timeout (4 s per request). On any network or parse error the check stays silent and exits 0, so it never
  blocks or delays a build.
- --download and --install only accept a zip whose one top folder is wraeclast-architect/ with a SKILL.md and a VERSION
  that equals the published version, and whose paths cannot escape the target folder.

WA_VERSION_BASE overrides the base URL and WA_VERSION_ZIP the zip URL template (the tests point them at local file:// copies).
"""
import io, json, os, re, shutil, sys, tempfile, time, urllib.request, zipfile
from pathlib import Path

NAME = "wraeclast-architect"
REPO = "CaustiSyn/Wraeclast"
BASES = ["https://raw.githubusercontent.com/%s/main/toolkit/%s/" % (REPO, NAME),
         "https://caustisyn.github.io/Wraeclast/toolkit/%s/" % NAME]
RELEASE_PAGE = "https://github.com/%s/releases/tag/toolkit-v{v}" % REPO
RELEASES = "https://github.com/%s/releases" % REPO
ZIP_URL = "https://github.com/%s/releases/download/toolkit-v{v}/%s-v{v}.zip" % (REPO, NAME)
UA = {"User-Agent": "wraeclast-architect-version-check"}
TIMEOUT = 4
HERE = Path(__file__).resolve().parent.parent


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def local_version(root=HERE):
    return (root / "VERSION").read_text().strip()


def fetch(url, limit=4 << 20):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=TIMEOUT) as r:
        return r.read(limit)


def zip_url(version):
    return os.environ.get("WA_VERSION_ZIP", ZIP_URL).format(v=version)


def bases():
    env = os.environ.get("WA_VERSION_BASE")
    return [env.rstrip("/") + "/"] if env else BASES


def remote(name):
    for b in bases():
        try:
            return fetch(b + name).decode("utf-8")
        except Exception:
            continue
    return None


def changes_since(changelog, have):
    """The CHANGELOG.md sections newer than `have`, newest first, as (version, [bullet lines])."""
    out = []
    for m in re.finditer(r"^## v(\S+)\n(.*?)(?=^## v|\Z)", changelog, re.M | re.S):
        if vtuple(m.group(1)) <= vtuple(have):
            break
        bullets = [l[2:].strip() for l in m.group(2).splitlines() if l.startswith("- ")]
        out.append((m.group(1), bullets))
    return out


def check():
    """{'installed', 'latest', 'newer', 'changes', 'zip', 'release'} or None when the latest version can't be read."""
    have = local_version()
    latest = remote("VERSION")
    if not latest or not re.fullmatch(r"\d+(\.\d+){1,3}", latest.strip()):
        return None
    latest = latest.strip()
    newer = vtuple(latest) > vtuple(have)
    changes = changes_since(remote("CHANGELOG.md") or "", have) if newer else []
    return {"installed": have, "latest": latest, "newer": newer, "changes": changes,
            "zip": zip_url(latest), "release": RELEASE_PAGE.format(v=latest), "releases": RELEASES}


def report(r):
    if not r["newer"]:
        return "Wraeclast Architect v%s is up to date." % r["installed"]
    lines = ["UPDATE AVAILABLE: Wraeclast Architect v%s is installed, v%s is published." % (r["installed"], r["latest"]), "",
             "What changed:"]
    for v, bullets in r["changes"]:
        lines.append("  v%s" % v)
        lines += ["    - %s" % (b if len(b) <= 220 else b[:217] + "...") for b in bullets]
    lines += ["", "Download: %s" % r["zip"], "Release page: %s (all releases: %s)" % (r["release"], r["releases"])]
    return "\n".join(lines)


def get_zip(version):
    """The release zip's bytes after checking its layout and version; raises ValueError otherwise."""
    data = fetch(zip_url(version), limit=64 << 20)
    z = zipfile.ZipFile(io.BytesIO(data))
    names = z.namelist()
    if not names or any(not n.startswith(NAME + "/") or ".." in Path(n).parts or n.startswith("/") for n in names):
        raise ValueError("zip does not hold one %s/ folder" % NAME)
    if NAME + "/SKILL.md" not in names or z.read(NAME + "/VERSION").decode().strip() != version:
        raise ValueError("zip has no SKILL.md or its VERSION is not %s" % version)
    return data


def download(out_dir):
    r = check()
    if not r:
        sys.exit("could not read the published version (offline?)")
    out = Path(out_dir) / ("%s-v%s.zip" % (NAME, r["latest"]))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(get_zip(r["latest"]))
    print(out)


def install(skill_dir):
    target = Path(skill_dir).resolve()
    skill = target / "SKILL.md"
    if not skill.is_file() or not re.search(r'^name:\s*"?%s"?\s*$' % NAME, skill.read_text(), re.M):
        sys.exit("%s is not a %s skill folder" % (target, NAME))
    if not os.access(target.parent, os.W_OK) or not os.access(target, os.W_OK):
        sys.exit("%s is read-only here (claude.ai skills are): upload the zip in claude.ai instead" % target)
    r = check()
    if not r:
        sys.exit("could not read the published version (offline?)")
    if not r["newer"]:
        print("already up to date (v%s)" % r["installed"])
        return
    data = get_zip(r["latest"])
    tmp = Path(tempfile.mkdtemp(prefix="wa_update_", dir=target.parent))
    zipfile.ZipFile(io.BytesIO(data)).extractall(tmp)
    backup = target.with_name("%s.bak-v%s-%d" % (target.name, r["installed"], int(time.time())))
    target.rename(backup)
    (tmp / NAME).rename(target)
    shutil.rmtree(tmp, ignore_errors=True)
    print("updated %s from v%s to v%s; the old copy is in %s" % (target, r["installed"], r["latest"], backup))


def main(argv):
    if "--download" in argv:
        return download(argv[argv.index("--download") + 1])
    if "--install" in argv:
        return install(argv[argv.index("--install") + 1])
    try:
        r = check()
    except Exception:
        r = None
    if r is None:
        return  # offline or blocked: say nothing, never block the build
    print(json.dumps(r, indent=1) if "--json" in argv else report(r))


if __name__ == "__main__":
    main(sys.argv[1:])
