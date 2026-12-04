# Research brief for subagents

For a large release, split the open items into 3 or 4 clusters by area and start one subagent per cluster in parallel. Each subagent gathers facts; you write the prose. Fill the template below: replace `<SANSARA>` and `<DOCS>` with the absolute paths of the sansara clone and the aidbox-docs checkout (a subagent starts without your shell variables), then the cluster name, the items with their commit hashes from the worksheet, the backport tags you know, and the items the edge section already covers.

```text
I'm writing Aidbox release notes for release <N><, LTS>. I need facts, not prose: for each item below, find out what changed from an Aidbox user's point of view.

## Sources
- Aidbox source: git repo `<SANSARA>` (GitHub HealthSamurai/sansara). READ ONLY: do not checkout, switch branches, or modify anything there. Use `git -C <SANSARA> show <hash>`, `git log -p`, `git show v<N>.0:<path>`, `git grep <pattern> v<N>.0`. Release range is `v<prev>.0..v<N>.0`. Some fixes were also backported to <prev> patch releases; I list the tag where known.
- GitHub context: `gh issue view N --repo HealthSamurai/sansara --comments`, `gh pr view N --repo HealthSamurai/sansara`, `gh pr list --repo HealthSamurai/sansara --state merged --search "<issue number>"`.
- Settings: `box/src/aidbox/settings/*.clj` at the tag gives the setting id, env var, default, and changelog. Tests in `box/test` show status codes and error messages.
- Docs repo: `<DOCS>/docs` (READ ONLY). Use it to find which page documents each behavior.
- Already covered in the release notes, don't research: <list>.

## Items (cluster: <name>)
1. <issue or commit group>: <hashes>. <What you want to know, e.g. "What was the visible bug?", "Which settings disappear?">
2. ...

## What to return
For each item, one block:
- refs: issue / commits / PR
- user-facing: yes / no (if no, one line why, and stop)
- change: precise before → after: endpoints, operations, parameters, HTTP status codes, OperationOutcome codes and messages, settings (with env var names), resource types, UI paths
- regression: the release that introduced the old behavior, if it's a regression
- breaking / needs user action: yes / no + what
- backported: <prev>.x tag if any
- docs: path + anchor in aidbox-docs that documents it, or "not documented"; flag any docs page that contradicts the new code or still describes removed functionality
Keep the report under 1200 words. Mark anything you inferred rather than verified in code or a test.
```

Clusters that worked for 2611:

- storage, REST, FHIR semantics (CRUD, search, PATCH, Binary, FAR, validation);
- security, access control, SMART (AccessPolicy, RPC policies, OrgBAC, scopes, secrets);
- platform, ops, modules (Java and PostgreSQL versions, observability, Multibox, topics, S3, CVE bumps, new operations);
- Formbox, SDC, Aidbox UI (aidbox-ui bumps, removed legacy forms, notebook cells).

For security items, ask the subagent to describe the exposure precisely but neutrally (what a caller could do before) and whether any configuration stops working, then decide the public wording yourself.
