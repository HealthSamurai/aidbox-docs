---
name: release-notes
description: Write Aidbox release notes in docs/overview/release-notes.md from sansara commits and closed sansara issues. Use when asked to write or prepare release notes for a release ("release notes для релиза 2611", "сделай release notes 2612 LTS", "release notes for 2701"), to add one change to the edge section ("добавь в release notes фикс #8983"), to move releases along edge → latest → stable and start the next month's edge skeleton ("сдвинь релизы"), or to find out what shipped between two Aidbox versions.
---

# Aidbox release notes

Release notes live in `docs/overview/release-notes.md`, one `##` section per month. The facts come from the Aidbox source repo **sansara** (`HealthSamurai/sansara`, a local clone: by default `../sansara` next to this repo; set `SANSARA` to its path if it lives elsewhere): the commits between two release tags and the issues closed in the release window. Every entry describes a change a user can see, verified against the code at the release tag.

Read these before writing:

- `references/format.md`: page layout, label rotation, entry templates with real examples, wording rules.
- `references/research-brief.md`: the brief for research subagents on large releases.
- The `Writing style` section of `CLAUDE.md`: no em dashes, no adverbs, active voice with a named actor.

## Modes

- **Release** ("release notes для релиза 2611"): turn the month's `edge` section into `latest`, move the previous releases down the `latest` → `stable` chain, start a fresh `edge` skeleton for the next month, add every user-visible change from `v<prev>.0..v<N>.0`, open a PR.
- **Move releases only** ("сдвинь релизы", "переведи 2611 в latest"): do items 1 to 3 of step 5 of the release workflow without collecting new entries, then step 6 and a PR titled `Release notes: move <N> to latest`.
- **Single entry** ("добавь в release notes ..."): add one change to the top `edge` section. Skip the collection script; research the one issue or PR, write the entry, open a small PR titled `Release notes: <change>`.

Versions are `YYMM`: 2611 is the November 2026 release, its section is `## November 2026`, and the tag `v2611.0` appears in early December. The previous version of 2601 is 2512.

## Ground rules

- **Sansara is read-only.** Never checkout, switch branches, or commit there: the user's working copy may sit on a feature branch. Read through `git -C "$SANSARA" show v2611.0:<path>`, `git grep <pattern> v2611.0`, `git log -p <hash>`, and `gh`. `git fetch` is fine.
- **Branch and PR, never `main`.** Release notes go to a `docs/release-notes-<N>` branch (or `docs/<topic>` for a single entry) with a PR against `main`, even though CLAUDE.md says to commit to main.
- **Shared checkout.** Other agents may work in this checkout or its worktrees. Check `git status` first, stage files by explicit path, and don't touch changes you didn't make.
- **No customer names** anywhere in the notes. Issue titles often start with one (`Acme: ...`); the worksheet lists the `cust-*` labels and title prefixes to grep for.
- **No issue numbers or GitHub links** in the page. They go into the commit message and the PR body.
- `docs/reference/all-settings.md` is generated from sansara by CI. Link to it, never edit it.
- `gh` must be on `PATH` and logged in to an account with access to `HealthSamurai/sansara` (`gh auth status`).

## Release workflow

### 1. Prepare

```bash
cd "$(git rev-parse --show-toplevel)"   # aidbox-docs root
export SANSARA="${SANSARA:-$(cd .. && pwd)/sansara}"   # sansara clone
git status --short            # changes you didn't make? don't switch branches here
git fetch origin -q
git switch -c docs/release-notes-<N> origin/main
```

If the checkout has someone else's uncommitted changes, work in a separate worktree instead: `git worktree add ../aidbox-docs-rn-<N> -b docs/release-notes-<N> origin/main`, and run every later command there (`bun install` once in the new worktree before `bun lint`).

Read the current top of `docs/overview/release-notes.md`: the `edge` section already holds entries that other PRs added during the month. They count as done; verify them later, don't duplicate them.

### 2. Collect

```bash
python3 .claude/skills/release-notes/scripts/collect.py <N> --board
```

It fetches sansara and writes `/tmp/release-notes-<N>/worksheet.md` (about 2 minutes with `--board`, seconds without). The worksheet has:

- the release tracking issue (`🏆 Release 2611 LTS — Ristretto`): the planned scope, its key features and security list, and whether the release is LTS. Planned is not shipped: the worksheet marks each referenced issue as in the range or not;
- commits on `origin/v<N>` after the tag: they ship in `<N>.1`, leave them out of `<N>`;
- range commits grouped by the issue in their subject (`[#8649]`, `[HealthSamurai/smartbox#1068]`), with the issue title, state, labels, and `[also 2610.3]` when a patch release of the previous version carries the same commit;
- commits without an issue, split into possibly user-facing and likely internal. Untagged commits hide real changes (security fixes, auth flows): read every one in the first list;
- sansara issues closed in the window that have no commit in the range, each marked as shipped before the range, after the cut, in a patch release, or no commit found;
- commits in the patch releases of the previous version;
- commits of `aidbox-ui` and `helm-charts` in the window. Aidbox UI reaches the image through `aidbox-ui` npm bumps in sansara;
- with `--board`, items in the Release column of the HS Products board (project 34);
- for every issue, the aidbox-docs commit that already references it.

### 3. Triage

Go through the worksheet and sort every group into one bucket:

| Bucket | Goes to |
|---|---|
| New capability: operation, setting, parameter, resource, UI page | **Features** |
| Fixed defect, faster path, better error, changed default that doesn't break anyone | **Bug fixes and improvements** |
| Removal, rename, stricter validation, different status code, anything that needs user action on upgrade | **Changes and deprecations** (`**BREAKING:**` when existing setups stop working) |
| CI, tests, build tooling, `CLAUDE.md`/`QA.md`/`TRIAGE.md`, refactoring with no visible effect, Aidbox cloud hosting internals | skip |
| Shipped in an earlier release, or lands after the cut | skip (if it's missing from the earlier notes, list it in the PR body) |

Group by user-visible change, not by commit: 33 commits of a refactoring issue can yield three entries or none. A commit that looks internal ("Move CI to Postgres 19", "Bump java") can still change what users run: check before you skip it. When you can't tell whether something is user-facing, research it; if you still can't tell, list it under "Needs a decision" in the PR.

### 4. Research

Each entry needs facts verified in code, not copied from a commit subject or issue title:

- the exact endpoint, operation, parameter, setting id and env var (`box/src/aidbox/settings/*.clj` holds id, env var, default, and the version changelog), status codes, OperationOutcome codes and messages (tests in `box/test` show them);
- the behavior before and after, from the diff (`git -C <sansara> show <hash>`) and the issue discussion (`gh issue view <n> --repo HealthSamurai/sansara --comments`, `gh pr view <n>`);
- for a regression, the release that introduced it: find the breaking commit (`git log -S`) and `git tag --contains <hash> | sort -V | head -1`;
- backports: the worksheet's `[also 2610.3]` marks;
- the docs page and anchor that describe the change (`grep -rn` in `docs/`), and any page that now contradicts the code.

For a release with more than about 15 open items, split them into 3 or 4 clusters by area (storage and REST; security and SMART; platform and modules; Formbox and UI) and run one research subagent per cluster in parallel with the brief from `references/research-brief.md`. Tell each one which items the edge section already covers. Review their reports: spot-check claims marked as inferred before you write them down.

### 5. Write

Edit `docs/overview/release-notes.md` following `references/format.md`:

1. Move the releases as in "Moving releases" of `format.md`: confirm on Docker Hub that `latest` points at N, then relabel three headings and add one: the month of N goes from `edge` to `latest, N` (`latest, N, LTS` for LTS), the previous `latest` becomes `stable, N-1`, the previous `stable` keeps only its version, and a new `edge` section for the next month goes on top.
2. Give the new `edge` section the skeleton from "Fresh edge skeleton" in `format.md`: `*   Aidbox FHIR server` with empty Features, Bug fixes and improvements, and Changes and deprecations labels.
3. In the section that became `latest`, wrap flat entries into product bullets (`*   Aidbox FHIR server`, `*   Formbox`, `*   Helm charts`) and delete subsection labels that stayed empty.
4. Write the new entries, then re-read the existing edge entries against the code and the research. Fix wording that drifted from the style rules; keep the facts others verified.
5. Order: Features by impact; in Changes and deprecations, `BREAKING` entries first.

For an **LTS** release (the tracking issue title says LTS), also add a row on top of the LTS table in `docs/overview/versioning.md`:

```bash
curl -s https://hub.docker.com/v2/repositories/healthsamurai/aidboxone/tags/<N> |
  python3 -c 'import json,sys; print([i["digest"] for i in json.load(sys.stdin)["images"] if i["architecture"] == "amd64"][0])'
```

The row links the amd64 image of the tag, `https://hub.docker.com/layers/healthsamurai/aidboxone/<N>/images/sha256-<hex>` (the Docker Hub layers page takes the image digest, not the digest of the multi-arch tag). It has `✔`, availability `YYYY-MM` of the release month, and end of life two years later. Change `✔` to `—` on rows whose end of life has passed.

Don't write new docs pages or fix other pages in the release notes PR unless the user asks. Missing docs and contradictions go to the PR body.

### 6. Check

```bash
SEC='November 2026'   # the released section
python3 .claude/skills/release-notes/scripts/check_links.py --section "$SEC"
sed -n "/^## $SEC/,/^## /p" docs/overview/release-notes.md > /tmp/rn-section.md
grep -n '—' /tmp/rn-section.md                                     # em dashes
grep -n -i -w -E 'just|really|actually|simply|automatically|seamless(ly)?|silently|immediately|significantly|robust|powerful' /tmp/rn-section.md
grep -n -i -E '<customer names from the worksheet, joined with |>' /tmp/rn-section.md
bun lint
```

`check_links.py` checks that every relative link and its `#anchor` resolve, which `bun lint` doesn't. Then read the section once more as a user who upgrades: every entry says what changed, where, and what to do if anything.

### 7. Commit and open the PR

Commit only the release notes files (and `versioning.md` for LTS):

```text
Release notes for 2611

Move version labels (December edge, 2611 latest LTS, 2610 stable) and add
2611 entries from v2610.0..v2611.0 in sansara.

Features: <short list>.
Fixes: <short list>.
Changes: <short list>.

Refs: HealthSamurai/sansara#8740, HealthSamurai/sansara#8649, ...
```

End the message with the co-author line from the session's attribution rules. Push the branch and create the PR with `gh pr create --base main`. PR body:

```markdown
## Summary

- Move version labels: December `edge` (empty), November `latest, 2611, LTS`, October `stable, 2610`, September `2609`.
- Add 2611 entries from `v2610.0..v2611.0` in sansara:
  - Features: ... (sansara#8740)
  - Fixes: ...
  - Changes: ...
  - Formbox: ...

## Needs a decision

- Items with unclear user impact, docs that contradict the code, features with no docs page, security wording to confirm.

## Left out

- What you skipped and why: internal, shipped in 2610, lands in 2611.1.
```

Report to the user in Russian: the PR link, what went in, and the "Needs a decision" list.

## Single-entry workflow

1. `git fetch origin -q && git switch -c docs/<topic> origin/main`.
2. Research the issue or PR as in step 4: what changed for the user, since which version, backports, docs page.
3. Add the entry to the top `edge` section under the matching label of the skeleton, indented by four spaces. If the section has no skeleton yet, create it as in "Fresh edge skeleton" of `references/format.md`. A Formbox or Helm charts entry gets its own product bullet with the three labels.
4. Run step 6 on the edge section, commit with `Release notes: <change>` and `Refs: HealthSamurai/sansara#<n>`, push, and open the PR.
