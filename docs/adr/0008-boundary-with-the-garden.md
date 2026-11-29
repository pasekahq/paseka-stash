# ADR-0008: Boundary with the memory (garden): pointers only

Status: Proposed
Date: 2026-11-29

## Context

- Paseka's long-term memory (the garden) keeps notes the assistant reads in later sessions and
  may share through paseka-gate.
- A value written into memory once is read into context again and again, and may be shared with
  peers.
- paseka-gate has a source registry that decides Allow, Ask or Never per source and peer, and
  detectors that include vault secrets (gate ADR 0018, 0021).

## Decision

1. The garden stores pointers, never values: a `vault:<handle>` reference and a short note such
   as "the bank login exists, in Stash". Writing a value into the garden is a bug.
2. When the assistant learns a secret from the owner (for example a pasted password), it calls
   `put` (ADR-0004) and keeps only the pointer.
3. paseka-gate's registry treats values held in Stash as a `VaultSecret` source, Never
   toward peers by default; the owner may change that only per item and per peer.
4. Detectors in paseka-gate match the exact values in outgoing content. Stash gives the
   gate a matcher, not the values: a keyed digest set (or a matching endpoint) that answers
   "this outgoing text contains item X" without revealing X.
5. The garden's importer and the engine's log writer run the same matcher and drop a value
   before it is stored.

## Options considered

- Let the garden store encrypted values: still a second copy, and decryption keys sit with the
  agent. Not taken.
- No detector, rely on "pointers only": misses the paste case and mistakes. Not taken.

## Consequences

- Old notes that contain values need a one-time sweep with the matcher; hits are moved into
  Stash and replaced by pointers.
- A keyed digest set lets an attacker with the key test guesses; the key stays with the broker
  and paseka-gate, never with the agent's tools. On the agent's own host root can read it
  (ADR-0003); an optional `separated` install keeps it off that host.

## Questions for the owner

1. Run the one-time sweep of the existing memory for values when Stash starts?
2. Should short, low-entropy values (PINs, short codes) be excluded from matching to avoid
   false hits?
