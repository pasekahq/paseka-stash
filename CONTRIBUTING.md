# Contributing to Stash

Thanks for helping. The organization-wide guide is
[pasekahq/.github CONTRIBUTING](https://github.com/pasekahq/.github/blob/main/CONTRIBUTING.md);
this file adds what is specific to `paseka-stash`. Coding agents (and humans) also follow
[AGENTS.md](AGENTS.md).

## ADR first

- The repository is in its design phase: ADRs only, no product code (ADR-0001). The Cargo
  workspace holds one empty placeholder crate so CI exercises the Rust checks.
- Nothing is built before its ADR is Accepted by the owner. A change to a decision is a new ADR
  or a PR that edits a Proposed one; an Accepted ADR is changed only by a superseding ADR.
- Format and the Proposed → Accepted step: [docs/adr/README.md](docs/adr/README.md).
- Security issues: never in public issues, see [SECURITY.md](SECURITY.md).

## Pull requests

- `main` is protected: every change lands through a pull request, is reviewed once by a
  maintainer and needs green CI. Squash merge is the default.
- Link the issue in the PR description with `Fixes #N` so it closes on merge.
- CI: `adr` (ADR format, index and links: `python3 ci/adr_lint.py` and its unit tests),
  `gitleaks` over the full history, `licence`, `rust` (fmt, clippy, test, cargo-deny on the
  placeholder crate), `actionlint` (workflows) and `markdownlint` (all Markdown files).

Run locally before you push:

```sh
python3 -m unittest discover -s ci -p 'test_*.py'
python3 ci/adr_lint.py .
```

## Licence

`paseka-stash` is licensed under [AGPL-3.0-only](LICENSE). Contributions are accepted under that
licence. There is no CLA and no sign-off (DCO) is required.
