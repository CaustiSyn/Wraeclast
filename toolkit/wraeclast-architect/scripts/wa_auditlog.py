#!/usr/bin/env python3
"""Version audit log for the offline app: who changed what, when, in which version, and whether Claude Code or a person made it.

  python wa_auditlog.py APP_DIR [CHANGELOG.md]     # writes APP_DIR/changelog.json
  python wa_auditlog.py --guide build.json guide.html [OUT.md]   # CHANGELOG.md next to the guide (and strips an old Changelog tab)

Every guide delivery includes CHANGELOG.md (run_pipeline.py runs --guide after the Credits tab): the build's own revisions from
meta.changelog (who asked, Claude Code or a person, what was added, changed, fixed or removed) and the builder versions. Since v5.6
guides have NO Changelog tab: the version history is shown in the app's own Changelog view on its main page, and build_app.py
removes the tab from guides rendered with v5.4 or v5.5.

build_app.py runs this on every build, so the app's Changelog view is regenerated from:
  * the app folder's git history (when APP_DIR is a git clone): one release per merged pull request or direct push,
    with every commit in it, its author, date, files and kind (Added, Fixed, Changed, Removed), and
  * the toolkit's CHANGELOG.md: what each toolkit version added, changed or fixed.

A commit counts as Claude Code when it carries a "Co-Authored-By: Claude ..." or "Claude-Session:" trailer, or Claude is
its author. Anything else is a user commit. Accounts are shown by name (PEOPLE below); email addresses are never written.
The view also checks GitHub for commits newer than this file when the app is online, so the newest merge shows before the
next build. Change the people HERE only; tests/regress.py (check "changelog") fails a log that drops a person, writes an
email address, or labels a Claude Code commit as a user commit.
"""
import datetime
import html as _html
import json
import os
import re
import subprocess
import sys

MARK = "wa-changelog"
# git author names / GitHub logins -> who they are. Lower case keys.
PEOPLE = {
    "syncrosys": "Sylvain Duval (Syncrosys)",
    "sylvain duval": "Sylvain Duval (Syncrosys)",
    "real-caustic": "Kevin Webb (RealCaustic)",
    "realcaustic": "Kevin Webb (RealCaustic)",
    "kevin webb": "Kevin Webb (RealCaustic)",
}
CLAUDE_TRAILER = re.compile(r"^(co-authored-by:\s*claude\b|claude-session:)", re.I | re.M)
SESSION = re.compile(r"^Claude-Session:\s*(https://claude\.ai/\S+)", re.I | re.M)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
TOOLKIT_V = re.compile(r"(?:toolkit[^\n]{0,20}?v|\(v)(\d+(?:\.\d+)+)", re.I)
SEP = "\x1e"


def person(name, email=""):
    """Display name for a git author or GitHub login. Never returns an email address."""
    key = (name or "").strip().lower()
    if key in PEOPLE:
        return PEOPLE[key]
    m = re.match(r"\d+\+([^@]+)@users\.noreply\.github\.com$", email or "")
    if m and m.group(1).lower() in PEOPLE:
        return PEOPLE[m.group(1).lower()]
    if key in ("claude", "claude code") or (email or "").lower() == "noreply@anthropic.com":
        return "Claude Code"
    return EMAIL.sub("", name or "unknown").strip() or "unknown"


def is_claude(name, email, message):
    return bool(CLAUDE_TRAILER.search(message or "")) or (name or "").strip().lower() == "claude" or (email or "").lower() == "noreply@anthropic.com"


def kind(title, branch=""):
    t = (title or "").strip().lower()
    b = (branch or "").lower()
    if re.match(r"(fix|fixed|fixes|repair|correct)\b", t) or b.startswith(("fix/", "bugfix/", "hotfix/")):
        return "Fixed"
    if re.match(r"(remove|removed|delete|drop)\b", t) or b.startswith("cleanup/"):
        return "Removed"
    if re.match(r"(add|added|new)\b", t) or b.startswith(("feature/", "add-", "feat/")):
        return "Added"
    return "Changed"


def item_kind(text):
    """Kind of a CHANGELOG.md line, which rarely starts with a verb: most lines describe something new."""
    head = text[:80].lower()
    if re.search(r"\b(fix|fixed|fixes|bug|broken|was wrong|restores?)\b", head) or head.startswith("found by"):
        return "Fixed"
    if re.match(r"(remove|removed|drop|dropped|delete|deleted)\b", head):
        return "Removed"
    if re.match(r"(change|changed|moved|rules from|switched|updated|replaces|renamed)\b", head) or "unchanged" in head or " updated " in head:
        return "Changed"
    return "Added"


def clean_body(message):
    """Commit body without the subject line and trailers; emails removed."""
    lines = (message or "").split("\n")[1:]
    keep = [l for l in lines if not re.match(r"\s*(co-authored-by|claude-session|signed-off-by):", l, re.I)]
    text = "\n".join(keep).strip()
    text = re.sub(r"([^\n])\n(?![\n*-])", r"\1 ", text)  # undo git's hard wrap inside a paragraph, keep lists and blank lines
    return EMAIL.sub("", text).strip()


def _git(repo, *args):
    return subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True, check=True).stdout


def _commit(repo, sha):
    out = _git(repo, "show", "-s", "--format=%H%x1e%P%x1e%an%x1e%ae%x1e%aI%x1e%B", sha)
    h, parents, an, ae, date, msg = out.split(SEP, 5)
    return dict(sha=h, parents=parents.split(), an=an, ae=ae, date=date, msg=msg.strip())


def _files(repo, sha):
    try:
        out = _git(repo, "show", "--format=", "--name-status", "--no-renames", sha)
    except subprocess.CalledProcessError:
        return []
    word = {"A": "added", "M": "changed", "D": "removed"}
    return [[word.get(l[0], "changed"), l.split("\t", 1)[1]] for l in out.splitlines() if "\t" in l]


def commit_entry(repo, c):
    title = c["msg"].split("\n", 1)[0]
    claude = is_claude(c["an"], c["ae"], c["msg"])
    s = SESSION.search(c["msg"])
    v = TOOLKIT_V.search(c["msg"])
    files = _files(repo, c["sha"])
    k = kind(title)
    if re.match(r"add files via upload", title, re.I) and files and not any(f[0] == "added" for f in files):
        k = "Changed"  # "Add files via upload" that only replaced existing files
    return dict(sha=c["sha"], date=c["date"][:10], title=EMAIL.sub("", title), body=clean_body(c["msg"]), kind=k,
                author=person(c["an"], c["ae"]), source="claude" if claude else "user", session=s.group(1) if s else "",
                toolkit=v.group(1) if v else "", files=files)


def from_git(repo, limit=500):
    """Releases, newest first: each merged pull request (with its commits) or each commit pushed straight to the branch."""
    if not os.path.isdir(os.path.join(repo, ".git")) and not os.path.isfile(os.path.join(repo, ".git")):
        return None
    try:
        shas = _git(repo, "rev-list", "--first-parent", "--max-count=%d" % limit, "HEAD").split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    releases = []
    for sha in shas:
        c = _commit(repo, sha)
        m = re.match(r"Merge pull request #(\d+) from (\S+)", c["msg"])
        if len(c["parents"]) > 1:
            branch = m.group(2).split("/", 1)[1] if m and "/" in m.group(2) else (m.group(2) if m else "")
            try:
                inner = _git(repo, "rev-list", "--reverse", "%s..%s" % (c["parents"][0], c["parents"][1])).split()
            except subprocess.CalledProcessError:
                inner = []
            commits = [commit_entry(repo, _commit(repo, s)) for s in inner]
            commits = [x for x in commits if not x["title"].startswith("Merge ")] or commits
            body = clean_body(c["msg"])
            title = body.split("\n", 1)[0] if body else (commits[-1]["title"] if commits else c["msg"].split("\n", 1)[0])
            srcs = {x["source"] for x in commits}
            tk = next((x["toolkit"] for x in reversed(commits) if x["toolkit"]), "")
            releases.append(dict(type="pr", pr=int(m.group(1)) if m else 0, sha=c["sha"], date=c["date"][:10], title=EMAIL.sub("", title),
                                 branch=branch, kind=kind(title, branch), merged_by=person(c["an"], c["ae"]),
                                 source=srcs.pop() if len(srcs) == 1 else "mixed", toolkit=tk, commits=commits))
        else:
            e = commit_entry(repo, c)
            releases.append(dict(type="push", pr=0, sha=c["sha"], date=e["date"], title=e["title"], branch="", kind=e["kind"],
                                 merged_by=e["author"], source=e["source"], toolkit=e["toolkit"], commits=[e]))
    n = len(releases)
    for i, r in enumerate(releases):
        r["release"] = n - i
    return releases


def repo_slug(repo):
    try:
        url = _git(repo, "remote", "get-url", "origin").strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else ""


def from_changelog(path):
    """Toolkit versions from CHANGELOG.md: [{version, title, items}], newest first as the file lists them."""
    if not path or not os.path.exists(path):
        return []
    out, cur = [], None
    for line in open(path, encoding="utf-8"):
        h = re.match(r"##\s+v?(\d+(?:\.\d+)*)\s*(.*)$", line)
        if h:
            cur = dict(version=h.group(1), title=h.group(2).strip(" ()-"), items=[])
            out.append(cur)
        elif line.startswith("## "):
            cur = None  # "Open items" and other sections are not versions
        elif cur is not None and line.strip().startswith("- "):
            cur["items"].append(EMAIL.sub("", line.strip()[2:].strip()))
        elif cur is not None and cur["items"] and line.startswith("  ") and line.strip():
            cur["items"][-1] += " " + line.strip()
    for v in out:
        v["items"] = [dict(kind=item_kind(t), text=t) for t in v["items"]]
    return out


def generate(app_dir, changelog_md=None):
    releases = from_git(app_dir)
    data = dict(mark=MARK, generated=datetime.date.today().isoformat(), repo=repo_slug(app_dir) if releases is not None else "",
                head=releases[0]["sha"] if releases else "", releases=releases or [], toolkit=from_changelog(changelog_md),
                people=sorted(set(PEOPLE.values())), names=PEOPLE)
    if releases is None:
        # not a git clone: keep the commit history an earlier build wrote, refresh only the toolkit versions
        old = os.path.join(app_dir, "changelog.json")
        if os.path.exists(old):
            try:
                prev = json.load(open(old, encoding="utf-8"))
                for k in ("repo", "head", "releases"):
                    data[k] = prev.get(k, data[k])
            except ValueError:
                pass
    return data


def write(app_dir, changelog_md=None):
    data = generate(app_dir, changelog_md)
    json.dump(data, open(os.path.join(app_dir, "changelog.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return data



# ----------------------------------------------------------------------------- per-guide history (CHANGELOG.md; the old in-guide tab is stripped)
GUIDE_MARK = "wa-guidelog"
KINDS = ("added", "changed", "fixed", "removed")
SRC_LABEL = {"claude": "Claude Code", "user": "User commit", "mixed": "Claude Code + user"}


def toolkit_version(changelog_md):
    v = from_changelog(changelog_md)
    return v[0]["version"] if v else ""


def guide_entries(build, current=""):
    """The build's own change history (meta.changelog), newest first. A build without one gets a single "generated" entry."""
    m = build.get("meta", {})
    out = []
    for e in m.get("changelog") or []:
        src = str(e.get("source", "claude")).lower()
        out.append(dict(version=str(e.get("version", "")), date=str(e.get("date", "")), by=EMAIL.sub("", str(e.get("by", ""))).strip(),
                        source=src if src in SRC_LABEL else "claude", toolkit=str(e.get("toolkit", "")),
                        **{k: [EMAIL.sub("", str(x)) for x in (e.get(k) or [])] for k in KINDS}))
    if not out and current:
        out.append(dict(version="1", date=str(m.get("verified_on", "")), by="", source="claude", toolkit=current,
                        added=["Guide generated by WraeclastArchitect" + (" v" + current if current else "") + "."], changed=[], fixed=[], removed=[]))
    out.sort(key=lambda e: e["date"], reverse=True)
    return out


def guide_history(app_dir, slug, releases=None):
    """Commits in the app repository that touched this guide or its loot filter, newest first, with the PR that brought them in."""
    rel = releases if releases is not None else (from_git(app_dir) or [])
    paths = {"guides/%s.html" % slug, "filters/%s.filter" % slug}
    out = []
    for r in rel:
        for c in reversed(r["commits"]):
            if any(f[1] in paths for f in c["files"]):
                out.append(dict(c, pr=r["pr"], merged_by=r["merged_by"], release=r["release"]))
    return out


def _e(t):
    return _html.escape(str(t)).encode("ascii", "xmlcharrefreplace").decode()


def strip_guide(page):
    """Remove the per-guide Changelog tab (toolkit v5.4-5.5) from a rendered guide. Since v5.6 the version history lives only in the
    app's own Changelog view and in the CHANGELOG.md delivered with each guide. Returns the page unchanged when it has no tab."""
    page = re.sub(r"/\* %s built=[\d.]* \*/.*?/\* /%s \*/\n?" % (GUIDE_MARK, GUIDE_MARK), "", page, flags=re.S)
    return page.replace(',["changelog","Changelog"]', "").replace('["changelog","Changelog"],', "")


def markdown(title, entries, history, toolkit, current):
    out = ["# Changelog: " + title, "", "Built with WraeclastArchitect" + (" v" + current if current else "") + ".", "", "## This guide", ""]
    for e in entries:
        out.append("### " + ("Revision " + e["version"] if e["version"] else "Revision") + (" (" + e["date"] + ")" if e["date"] else ""))
        out.append("")
        out.append("- Made by: " + SRC_LABEL[e["source"]] + (" (requested by " + e["by"] + ")" if e["by"] and e["source"] == "claude" else (", " + e["by"] if e["by"] else "")))
        if e["toolkit"]:
            out.append("- Toolkit: v" + e["toolkit"])
        for k in KINDS:
            for x in e[k]:
                out.append("- " + k.title() + ": " + x)
        out.append("")
    if history:
        out += ["## In the app", ""]
        for c in history:
            out.append("- %s %s [%s, %s] %s (%s%s)" % (c["date"], c["sha"][:7], SRC_LABEL[c["source"]], c["kind"], c["title"], c["author"],
                                                     ", PR #%d" % c["pr"] if c.get("pr") else ""))
        out.append("")
    for v in toolkit:
        if v["version"] == current:
            out += ["## Builder v" + v["version"], ""] + ["- %s: %s" % (i["kind"], i["text"]) for i in v["items"]] + [""]
    return "\n".join(out)


def build_from_page(page):
    """The build JSON a rendered guide embeds (render_guide.py writes it to <script id="build-data">), or None."""
    m = re.search(r'<script id="build-data" type="application/json">(.*?)</script>', page, re.S)
    try:
        return json.loads(m.group(1).replace("<\\/", "</")) if m else None
    except ValueError:
        return None


def add_to_guide(build, page, changelog_md, app_dir=None, slug=None, releases=None, generated=False):
    """The guide's version history for CHANGELOG.md: the build's own revisions, the app history (when app_dir is a git clone) and the
    builder versions. The guide page itself gets no Changelog tab (removed in v5.6 at Syl's request: the app's main page has the
    Changelog view), so the returned page is the input with any old tab stripped."""
    toolkit = from_changelog(changelog_md)
    built = toolkit[0]["version"] if toolkit else ""
    build = build or build_from_page(page)
    entries = guide_entries(build, built) if build else []
    history = guide_history(app_dir, slug, releases) if app_dir and slug else []
    return strip_guide(page), (entries, history, toolkit, built)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    CL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "CHANGELOG.md")
    if sys.argv[1] == "--guide":  # wa_auditlog.py --guide build.json guide.html [CHANGELOG_OUT.md]
        if len(sys.argv) < 4:
            sys.exit(__doc__)
        b = json.load(open(sys.argv[2], encoding="utf-8"))
        g = sys.argv[3]
        try:
            page, (entries, history, toolkit, current) = add_to_guide(b, open(g, encoding="utf-8").read(), CL, generated=True)
        except ValueError as e:
            sys.exit("ERROR " + str(e))
        open(g, "w", encoding="utf-8").write(page)
        md = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(g)), "CHANGELOG.md")
        open(md, "w", encoding="utf-8").write(markdown(b.get("meta", {}).get("title", "guide"), entries, history, toolkit, current))
        print("OK    %s written (%d revision(s), builder v%s); no Changelog tab in %s" % (md, len(entries), current, g))
        sys.exit(0)
    d = write(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else CL)
    c = sum(len(r["commits"]) for r in d["releases"])
    cl = sum(1 for r in d["releases"] for x in r["commits"] if x["source"] == "claude")
    print("OK    changelog.json: %d release(s), %d commit(s) (%d Claude Code, %d user), %d toolkit version(s)" % (len(d["releases"]), c, cl, c - cl, len(d["toolkit"])))
