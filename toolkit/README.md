# Toolkit: the Wraeclast Architect skill source

`toolkit/wraeclast-architect/` is the canonical source of the Claude skill that writes every guide in this app.
There is one skill (`wraeclast-architect`; the old base copy and the `-v5` overlay were merged in v5.13.1).
The pinned version is in `toolkit/VERSION` and must match the top entry of the skill's `CHANGELOG.md`.

**This repository is public**, and GitHub Pages serves this folder too, so everything in `toolkit/` is publicly readable
(including the Credits text with both creators' names and emails, which the published guides already show).

## How a change flows

1. **Change the skill here** on a branch and open a pull request. Add a version entry at the top of
   `wraeclast-architect/CHANGELOG.md`, bump `toolkit/VERSION` and the `toolkit vX.Y` in SKILL.md's description.
2. **Run the regression suite** before asking for review:

        export WA_TREE=/path/to/skilltree-export/data.json   # github.com/grindinggear/skilltree-export
        python3 -I toolkit/wraeclast-architect/tests/regress.py

   The browser checks need Python Playwright with Chromium; without it they print a WARN and are skipped.
3. **Merge**, then build the upload zip: `python3 -I toolkit/package.py` writes `toolkit/dist/wraeclast-architect-vX.Y.zip`
   (git ignores `toolkit/dist/`). It refuses to build if the versions disagree or the Credits / copyright notice is missing.
   Tag the merge commit `toolkit-vX.Y` and attach the zip to that GitHub release.
4. **Update the installed skill**: each of us uploads the zip in claude.ai (Customize > Skills), replacing the old one.
5. **Publish guides** as before with the skill's `scripts/build_app.py` against a clone of this repository.

The claude.ai project's `knowledge/claude/wraeclast-architect/` and `releases/` are a mirror of this folder: sync them from `main`,
never edit them directly.

Seeded 2026-12-13 from the v5.17 skill installed on Syl's claude.ai account (byte-identical to it); all 10 regression fixtures passed.
