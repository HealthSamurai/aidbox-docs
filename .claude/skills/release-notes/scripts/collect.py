#!/usr/bin/env python3
"""Collect the raw material for Aidbox release notes from sansara.

Usage:
  collect.py <version> [--prev VERSION] [--sansara PATH] [--docs PATH]
             [--out DIR] [--board] [--no-fetch]

<version> is the release being described, e.g. 2611. The range is
v<prev>.0..v<version>.0, where <prev> defaults to the previous month
(2601 -> 2512). If the v<version>.0 tag does not exist yet (edge notes during
the month), the range ends at origin/master.

The worksheet lists:
  - the release tracking issue ("Release 2611 LTS ..."): planned scope, LTS flag;
  - commits on the release branch after the tag (they ship in <version>.1);
  - commits in the range, grouped by the issue in their subject;
  - commits without an issue, split into possibly user-facing and internal;
  - sansara issues closed in the release window with no commit in the range;
  - commits in the patch releases of <prev> (backports);
  - with --board, HS Products board items in the Release column.

Every issue entry says whether an aidbox-docs commit already references it.
Reads sansara through git and gh only: never checks out or writes there.
Prints the path of <out>/worksheet.md.
"""

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GH = "gh"
# This script lives in <aidbox-docs>/.claude/skills/release-notes/scripts/.
DOCS_ROOT = str(Path(__file__).resolve().parents[4])
ORG = "HealthSamurai"

# Subjects of [misc] or untagged commits that are almost always internal.
INTERNAL_RE = re.compile(
    r"\b(ci|drone|telegram|flaky|e2e|tests?|triage|gen-doc|lint|cosign|"
    r"publish-docker|bin/common|readme|typo|smoke|dev env|local dev|"
    r"workflow|github actions|renovate|dependabot)\b",
    re.I,
)
SUBJECT_KEY_RE = re.compile(r"^\[(?:(?P<repo>[\w.-]+/[\w.-]+))?#(?P<num>\d+)\]")
PR_RE = re.compile(r"\(#(\d+)\)\s*$")


def run(cmd, cwd=None, check=True):
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and res.returncode != 0:
        sys.exit(f"command failed: {' '.join(cmd)}\n{res.stderr.strip()}")
    return res.stdout


def git(repo, *args, check=True):
    return run(["git", "-C", repo, *args], check=check)


def ref_exists(repo, ref):
    res = subprocess.run(
        ["git", "-C", repo, "rev-parse", "--verify", "-q", ref + "^{commit}"],
        capture_output=True,
    )
    return res.returncode == 0


def prev_version(v):
    yy, mm = int(v[:2]), int(v[2:])
    return f"{yy - 1:02d}12" if mm == 1 else f"{yy:02d}{mm - 1:02d}"


def commit_date(repo, ref):
    return git(repo, "log", "-1", "--format=%cs", ref).strip()


def log_entries(repo, rng, extra=()):
    """Non-merge commits as dicts with hash, date, author, subject, body."""
    out = git(
        repo, "log", "--no-merges", *extra,
        "--format=%h%x1f%cs%x1f%an%x1f%s%x1f%b%x1e", rng,
    )
    entries = []
    for rec in out.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        h, d, a, s, b = (rec.split("\x1f") + [""] * 5)[:5]
        entries.append({"hash": h, "date": d, "author": a, "subject": s, "body": b})
    return entries


def issue_key(subject):
    m = SUBJECT_KEY_RE.match(subject)
    if m:
        repo = m.group("repo") or f"{ORG}/sansara"
        return f"{repo}#{m.group('num')}"
    if subject.startswith("[misc]"):
        return "misc"
    return "none"


def mentions(text, num):
    return re.search(rf"#{num}(?!\d)", text) is not None


def norm_subject(s):
    s = PR_RE.sub("", s).strip()
    return re.sub(r"\s+", " ", s)


def gh_json(args):
    res = subprocess.run([GH, *args], capture_output=True, text=True)
    if res.returncode != 0:
        return None
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError:
        return None


def fetch_issue(key):
    repo, num = key.split("#")
    data = gh_json([
        "issue", "view", num, "--repo", repo,
        "--json", "number,title,state,stateReason,labels,closedAt,url",
    ])
    if data is None:
        data = gh_json([
            "pr", "view", num, "--repo", repo,
            "--json", "number,title,state,labels,closedAt,url",
        ])
        if data is not None:
            data["isPR"] = True
    return key, data


def fmt_issue(data):
    if not data:
        return "(not found with gh)"
    labels = ",".join(l["name"] for l in data.get("labels", []))
    state = data.get("state", "?").lower()
    if data.get("stateReason") and data["stateReason"] not in ("COMPLETED", ""):
        state += f"/{data['stateReason'].lower()}"
    if data.get("closedAt"):
        state += f" {data['closedAt'][:10]}"
    kind = "PR " if data.get("isPR") else ""
    lab = f" [{labels}]" if labels else ""
    return f"{kind}{data['title']}{lab} ({state})"


def repo_commits(repo, since, until):
    """Non-merge commit subjects of another HealthSamurai repo in a date window."""
    res = subprocess.run([
        GH, "api", "--paginate",
        f"repos/{ORG}/{repo}/commits?since={since}T00:00:00Z&until={until}T23:59:59Z&per_page=100",
        "--jq", r'.[] | [.sha[0:10], .commit.author.date[0:10], .commit.author.name, '
                r'(.commit.message | split("\n")[0])] | @tsv',
    ], capture_output=True, text=True)
    if res.returncode != 0:
        return None
    rows = [l.split("\t") for l in res.stdout.splitlines() if l.strip()]
    return [r for r in rows if len(r) == 4 and not r[3].startswith("Merge ")]


def find_release_issue(version):
    """The sansara tracking issue titled like '🏆 Release 2611 LTS — Ristretto'."""
    found = gh_json([
        "issue", "list", "--repo", f"{ORG}/sansara", "--state", "all",
        "--search", f"Release {version} in:title",
        "--limit", "20", "--json", "number,title,url,body,state",
    ]) or []
    for it in found:
        if re.search(rf"\bRelease {version}\b", it["title"]):
            return it
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("version", help="release being described, e.g. 2611")
    ap.add_argument("--prev", help="previous release (default: previous month)")
    ap.add_argument("--sansara", default=os.environ.get("SANSARA", os.path.join(os.path.dirname(DOCS_ROOT), "sansara")),
                    help="sansara clone (default: $SANSARA, else ../sansara next to aidbox-docs)")
    ap.add_argument("--docs", default=os.environ.get("AIDBOX_DOCS", DOCS_ROOT),
                    help="aidbox-docs checkout (default: $AIDBOX_DOCS, else the repo this script is in)")
    ap.add_argument("--out", help="output dir (default: /tmp/release-notes-<version>)")
    ap.add_argument("--board", action="store_true", help="also list board items in the Release column")
    ap.add_argument("--repos", default="aidbox-ui,helm-charts",
                    help="other HealthSamurai repos to list commits from (comma-separated, empty to skip)")
    ap.add_argument("--no-fetch", action="store_true", help="skip git fetch in sansara")
    a = ap.parse_args()

    new = a.version
    prev = a.prev or prev_version(new)
    S = a.sansara
    if not os.path.exists(os.path.join(S, ".git")):
        sys.exit(f"sansara clone not found at {S}: set SANSARA or pass --sansara")
    out_dir = a.out or f"/tmp/release-notes-{new}"
    os.makedirs(out_dir, exist_ok=True)

    if not a.no_fetch:
        git(S, "fetch", "origin", "--tags", "--prune", "-q")

    start = f"v{prev}.0"
    if not ref_exists(S, start):
        sys.exit(f"tag {start} not found in {S}")
    new_tag = f"v{new}.0"
    released = ref_exists(S, new_tag)
    end = new_tag if released else "origin/master"
    start_date = commit_date(S, start)
    end_date = commit_date(S, end) if released else dt.date.today().isoformat()

    rng = log_entries(S, f"{start}..{end}")
    merges = int(git(S, "rev-list", "--count", "--merges", f"{start}..{end}").strip())

    # Commits on the release branch after the tag ship in the first patch.
    after_tag = []
    if released and ref_exists(S, f"origin/v{new}"):
        after_tag = log_entries(S, f"{new_tag}..origin/v{new}")
    # Commits on master after the cut belong to the next release.
    after_cut = log_entries(S, f"{end}..origin/master") if released else []
    # History before the range, to tell "already shipped" from "missing".
    before = log_entries(S, start, extra=("--since", f"{start_date} -400 days"))

    # Backports: patch tags of the previous release.
    patch_tags = [
        t for t in git(S, "tag", "-l", f"v{prev}.*", "--sort=v:refname").split()
        if re.fullmatch(rf"v{prev}\.\d+", t) and t != start
    ]
    patches = []
    lo = start
    for t in patch_tags:
        patches.append((t, commit_date(S, t), log_entries(S, f"{lo}..{t}")))
        lo = t
    patch_of_subject = {}
    for t, _, commits in patches:
        for c in commits:
            patch_of_subject.setdefault(norm_subject(c["subject"]), t[1:])

    # Group range commits by issue key.
    groups, order = {}, []
    for c in rng:
        k = issue_key(c["subject"])
        c["pr"] = (PR_RE.search(c["subject"]) or [None, None])[1]
        c["backport"] = patch_of_subject.get(norm_subject(c["subject"]))
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(c)
    issue_keys = [k for k in order if k not in ("misc", "none")]

    # Closed sansara issues in the window.
    closed = gh_json([
        "issue", "list", "--repo", f"{ORG}/sansara", "--state", "closed",
        "--search", f"closed:{start_date}..{end_date} reason:completed",
        "--limit", "1000", "--json", "number,title,labels,closedAt,url",
    ]) or []

    # aidbox-docs commits since the window start that reference sansara issues.
    docs_refs = {}
    if os.path.isdir(os.path.join(a.docs, ".git")) or os.path.isfile(os.path.join(a.docs, ".git")):
        for c in log_entries(a.docs, "origin/main", extra=("--since", f"{start_date} -10 days")):
            text = c["subject"] + "\n" + c["body"]
            for m in re.finditer(r"(?:sansara#|sansara/issues/|\[#)(\d+)", text):
                docs_refs.setdefault(m.group(1), []).append(f"{c['hash']} {c['subject']}")

    # Issue details, in parallel.
    keys = set(issue_keys)
    with ThreadPoolExecutor(max_workers=8) as pool:
        details = dict(pool.map(fetch_issue, sorted(keys)))

    rel_issue = find_release_issue(new)
    in_range_nums = {k.split("#")[1] for k in issue_keys if k.startswith(f"{ORG}/sansara#")}
    range_text = "\n".join(c["subject"] + "\n" + c["body"] for c in rng)

    lines = []
    w = lines.append
    w(f"# Release notes worksheet: {new}\n")
    w(f"- Range: `{start}` ({start_date}) .. `{end}` ({end_date}), "
      f"{len(rng)} commits, {merges} merges skipped")
    w(f"- Mode: {'release (tag exists)' if released else 'edge (no tag yet, range ends at origin/master)'}")
    if patches:
        w("- Patch releases of " + prev + ": " + ", ".join(f"{t[1:]} ({d})" for t, d, _ in patches))
    w(f"- Closed sansara issues in the window: {len(closed)}")
    if rel_issue:
        lts = "yes" if re.search(r"\bLTS\b", rel_issue["title"]) else "no"
        w(f"- Release issue: #{rel_issue['number']} {rel_issue['title']} (LTS: {lts})")
    w("")
    titles = [it["title"] for it in closed] + [d["title"] for d in details.values() if d]
    labels = [l["name"] for it in closed for l in it.get("labels", [])]
    labels += [l["name"] for d in details.values() if d for l in d.get("labels", [])]
    cust = sorted({l[5:] for l in labels if l.lower().startswith("cust-")})
    prefixes = sorted({m.group(1) for t in titles
                       for m in [re.match(r"([A-Z][\w&.' -]{1,24}):\s", t)] if m})
    w("Customer names prefix many issue titles (`Acme: ...`). Never copy them into the notes.")
    w(f"- `cust-*` labels: {', '.join(cust) or 'none'}")
    w(f"- Title prefixes (customers and module names mixed): {', '.join(prefixes)}\n")

    if rel_issue:
        w(f"## Release tracking issue: {rel_issue['title']}\n")
        w(f"{rel_issue['url']} ({rel_issue['state'].lower()})\n")
        w("Planned scope, built from the board's Release column. Planned is not shipped: "
          "check every item against the range.\n")
        body = re.split(r"\n## Release activities", rel_issue.get("body") or "")[0].strip()
        refs = sorted({int(n) for n in re.findall(r"(?<![\w/])#(\d{3,5})\b", body)})
        if refs:
            marks = []
            for n in refs:
                where = "in range" if str(n) in in_range_nums else (
                    "range commit body" if mentions(range_text, n) else "NOT in range")
                marks.append(f"#{n} ({where})")
            w("Referenced issues: " + ", ".join(marks) + "\n")
        w("<details><summary>Issue body</summary>\n")
        w(re.sub(r"(?m)^(#{1,3}) ", lambda m: "#" * (len(m.group(1)) + 3) + " ", body))
        w("\n</details>\n")

    if after_tag:
        w(f"## On origin/v{new} after the {new_tag} tag (ships in {new}.1)\n")
        for c in after_tag:
            w(f"- {c['hash']} {c['date']} {c['author']} | {c['subject']}")
        w("")

    w("## Work items in the range, grouped by issue\n")
    for k in issue_keys:
        num = k.split("#")[1]
        info = fmt_issue(details.get(k))
        w(f"### {k}: {info}")
        if details.get(k) and details[k].get("url"):
            w(f"{details[k]['url']}")
        bps = sorted({c["backport"] for c in groups[k] if c["backport"]})
        if bps:
            w(f"Backported: {', '.join(bps)}")
        if k.endswith(f"/sansara#{num}") and num in docs_refs:
            w("aidbox-docs: " + "; ".join(docs_refs[num]))
        for c in groups[k]:
            bp = f" [also {c['backport']}]" if c["backport"] else ""
            w(f"- {c['hash']} {c['date']} {c['author']} | {c['subject']}{bp}")
        w("")

    misc = groups.get("misc", []) + groups.get("none", [])
    user_facing = [c for c in misc if not INTERNAL_RE.search(c["subject"])]
    internal = [c for c in misc if INTERNAL_RE.search(c["subject"])]
    w("## Commits without an issue, possibly user-facing\n")
    w("Untagged commits often hide real features (security work, auth flows). Read each one.\n")
    for c in user_facing:
        bp = f" [also {c['backport']}]" if c["backport"] else ""
        pr = f" PR #{c['pr']}" if c["pr"] else ""
        w(f"- {c['hash']} {c['date']} {c['author']} | {c['subject']}{bp}{pr}")
    w("")
    w("## Commits without an issue, likely internal (CI, tests, tooling)\n")
    for c in internal:
        w(f"- {c['hash']} {c['date']} {c['author']} | {c['subject']}")
    w("")

    w("## Closed sansara issues in the window without commits in the range\n")
    w("Check each: shipped earlier, lands in the next release, fixed in another repo "
      "(aidbox-ui, formbox, smartbox, helm-charts), or no code change.\n")
    for it in sorted(closed, key=lambda x: x["number"]):
        n = str(it["number"])
        if n in in_range_nums:
            continue
        labels = ",".join(l["name"] for l in it.get("labels", []))
        lab = f" [{labels}]" if labels else ""
        where = []
        if mentions(range_text, n):
            where.append("mentioned in a range commit body")
        hits = [c for c in before if mentions(c["subject"] + "\n" + c["body"], n)]
        if hits:
            where.append(f"shipped before {start}: {hits[0]['hash']} {hits[0]['date']}")
        hits = [c for c in after_cut if mentions(c["subject"] + "\n" + c["body"], n)]
        if hits:
            where.append(f"after the cut (next release): {hits[0]['hash']}")
        hits = [c for _, _, cs in patches for c in cs if mentions(c["subject"] + "\n" + c["body"], n)]
        if hits:
            where.append("in a patch release")
        if not where:
            where.append("no sansara commit found")
        docs = f"; aidbox-docs: {'; '.join(docs_refs[n])}" if n in docs_refs else ""
        w(f"- #{n} {it['title']}{lab}, closed {it['closedAt'][:10]}: {', '.join(where)}{docs}")
        w(f"  {it['url']}")
    w("")

    if patches:
        w(f"## Patch releases of {prev} (backports)\n")
        w("A fix that also shipped in a patch release gets `NNNN.x has the fix too` in its entry.\n")
        range_subjects = {norm_subject(c["subject"]) for c in rng}
        for t, d, commits in patches:
            w(f"### {t[1:]} ({d})")
            for c in commits:
                mark = "" if norm_subject(c["subject"]) in range_subjects else " [not in the range under this subject]"
                w(f"- {c['hash']} {c['author']} | {c['subject']}{mark}")
            w("")

    for repo in [r for r in a.repos.split(",") if r.strip()]:
        rows = repo_commits(repo.strip(), start_date, end_date)
        w(f"## {ORG}/{repo} commits in the window\n")
        if rows is None:
            w("(could not read the repo with gh)\n")
            continue
        if repo == "aidbox-ui":
            w("Aidbox UI ships in the image through the aidbox-ui npm bumps in sansara. "
              "UI features go under Aidbox FHIR server (or Formbox for forms).\n")
        for sha, d, author, subj in rows:
            w(f"- {sha} {d} {author} | {subj}")
        w("")

    if a.board:
        items = gh_json([
            "project", "item-list", "34", "--owner", ORG, "--limit", "5000", "--format", "json",
        ])
        w("## HS Products board, Release column\n")
        if not items:
            w("(could not read the board: check `gh auth status` and the read:project scope)\n")
        else:
            for it in items.get("items", []):
                if it.get("status") != "Release":
                    continue
                content = it.get("content", {})
                num = content.get("number")
                repo = content.get("repository", "")
                mark = ""
                if repo.endswith("/sansara") and str(num) in in_range_nums:
                    mark = " [in range]"
                w(f"- {repo}#{num} {it.get('title')}{mark} {content.get('url', '')}")
            w("")

    path = os.path.join(out_dir, "worksheet.md")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(path)


if __name__ == "__main__":
    main()
