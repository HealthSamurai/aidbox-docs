#!/usr/bin/env python3
"""Check relative links and their #anchors in a section of the release notes.

Usage:
  check_links.py [--file docs/overview/release-notes.md] [--section REGEX]

--section picks the `## ` section whose heading matches REGEX (default: the
first section). `bun lint` checks that linked files exist but not anchors;
this script checks both. Anchors resolve to heading slugs (lowercase, every
run of characters other than letters, digits, and `_` becomes one hyphen, so
`security.audit-log settings` -> `security-audit-log-settings`) or to explicit
`id="..."` / `name="..."` attributes, as in all-settings.md. Headings with `$`
or a leading `_` may slug differently on the site: open the page to confirm.
Exit code 1 when a link is broken.
"""

import argparse
import os
import re
import sys

LINK_RE = re.compile(r"\]\((?!https?://|mailto:|#)([^)\s]+?)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
ID_RE = re.compile(r"""\b(?:id|name)=["']([^"']+)["']""")


def slug(text):
    text = re.sub(r"<[^>]+>", "", text)          # inline html such as <a id=...>
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links -> their text
    text = text.replace("`", "").replace("\\", "").strip().lower()
    return re.sub(r"[^\w]+", "-", text).strip("-")


def anchors(path):
    found, counts = set(), {}
    in_code = False
    with open(path) as f:
        for line in f:
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            found.update(ID_RE.findall(line))
            m = HEADING_RE.match(line)
            if m:
                s = slug(m.group(2))
                n = counts.get(s, 0)
                counts[s] = n + 1
                found.add(s if n == 0 else f"{s}-{n}")
    return found


def section_text(path, pattern):
    lines = open(path).read().split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith("## ")]
    if not starts:
        return "\n".join(lines), 0
    if pattern:
        rx = re.compile(pattern)
        hit = [i for i in starts if rx.search(lines[i])]
        if not hit:
            sys.exit(f"no '## ' section matches {pattern!r}")
        begin = hit[0]
    else:
        begin = starts[0]
    nxt = [i for i in starts if i > begin]
    end = nxt[0] if nxt else len(lines)
    return "\n".join(lines[begin:end]), begin


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", default="docs/overview/release-notes.md")
    ap.add_argument("--section", help="regex for the '## ' heading of the section to check")
    a = ap.parse_args()

    text, offset = section_text(a.file, a.section)
    base = os.path.dirname(os.path.abspath(a.file))
    cache, bad, total = {}, 0, 0
    for i, line in enumerate(text.split("\n")):
        for target in LINK_RE.findall(line):
            path, _, frag = target.partition("#")
            if not path.endswith(".md"):
                continue
            total += 1
            full = os.path.normpath(os.path.join(base, path))
            if not os.path.exists(full):
                print(f"{a.file}:{offset + i + 1}: missing file {path}")
                bad += 1
                continue
            if frag:
                if full not in cache:
                    cache[full] = anchors(full)
                if frag not in cache[full]:
                    print(f"{a.file}:{offset + i + 1}: no anchor #{frag} in {path}")
                    bad += 1
    print(f"checked {total} links, {bad} broken")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
