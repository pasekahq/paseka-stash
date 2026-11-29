# ADR-0001: Record decisions as ADRs; nothing is built before its ADR is Accepted

Status: Proposed
Date: 2026-11-29

## Context

- sekretnitsa handles the owner's most sensitive data. A wrong early choice (where values live,
  who can release them) is expensive to undo once secrets have moved.
- Much of the design was discussed in chats with the owner. Those talks are private and
  scattered; decisions drifted between them (for example, whether secrets belong inside
  paseka-gate or in their own module).
- Coding agents write most of the code in Paseka repositories. They act on what is written down.
- paseka and paseka-gate already keep decisions as ADRs with `Status:` and `Date:` lines.

## Decision

1. Every design decision is an ADR in `docs/adr/`, in English, in the format of
   `0000-template.md`: `# ADR-NNNN: Title`, `Status:`, `Date:`, then Context, Decision, Options
   considered, Consequences, Questions for the owner.
2. Statuses: Proposed, Accepted, Rejected, `Superseded by ADR-NNNN`. Only the owner accepts or
   rejects, by a pull request that changes the status line and the index (`docs/adr/README.md`).
3. No product code (crates, binaries, install scripts) is merged before the ADR that decides it
   is Accepted. Tooling for the repository itself (CI, the ADR linter) is not product code.
4. An Accepted ADR is not rewritten. A change is a new ADR that supersedes it.
5. CI (`adr` job, `ci/adr_lint.py`) checks names, contiguous numbers, the header lines, the three
   required sections, the index and relative links. A PR that breaks them does not merge.
6. ADRs contain no secret values and no private details of any installation.

## Options considered

- Design doc in one file: easy to read, but no per-decision status, and agents cannot tell what
  is settled. Not taken.
- Issues/discussions: good for talk, bad as a durable record; not versioned with the code.
  Used for discussion only.
- Code first, document later: fastest, but the trust boundary (ADR-0003) decides the code shape.
  Not taken.

## Consequences

- Agents get a clear gate: no Accepted ADR, no code.
- Progress waits for the owner's review. The questions at the end of each ADR are meant to make
  that review short.
- The repo starts with ADRs, CI and policy files only, plus one empty placeholder crate so the
  `rust` CI job (fmt, clippy, test, cargo-deny) runs from the start. It is not product code.

## Questions for the owner

1. Is a PR that changes the status line (opened or approved by you) the right acceptance step,
   or do you want another signal (for example a label)?
2. May an ADR be Accepted with some questions left open, recorded as such in its Decision?
