# ADR-0013: One-server variant: the agent is clean when the owner approves

Status: Proposed
Date: 2026-11-29

## Context

- ADR-0003 assumes the agent may be malicious at any moment, and concludes that a value used on
  the agent's host is readable by an agent malicious during that use.
- The owner asked to consider a weaker model as a separate one-server variant: at the moment
  of an approval the agent is clean; later it can be turned, for example by a mail with a prompt
  read at night. The turned agent must find no trace of past reads of secrets and must not be
  able to repeat them.
- The mechanism is the same as in ADR-0003, ADR-0006 and ADR-0012: item keys wrapped to a key on
  the owner's phone, unwrapped for one request to a one-time key of the broker. This ADR states
  what that mechanism must also guarantee under the weaker model, and what it cannot.
- The reference host is an ordinary VPS: no TPM, no measured boot under the owner's control
  ([telegram-approval](../research/telegram-approval.md), L8).

## Decision

1. **No plaintext trace.** A value never enters the agent's context, transcripts, tool output,
   logs, the journal, swap or a core dump. The broker is its own service user; it takes the value
   from the phone's answer straight into the target and returns only ok or error:
   - fill: into the form field through the browser's or device's input channel, never as a
     command-line argument (no `adb shell input text <value>`) and never through the agent's
     shell;
   - inject: the proxy adds it to the outgoing request (ADR-0005);
   - process: a credential file in the unit's credential directory, removed when the unit stops.
   Memory rules as in ADR-0012, decision 5.
2. **No key at rest, erased after use.** No key that opens a value is on the host between
   operations. The phone's tap unwraps one item key to a one-time key; the broker erases the
   value, the item key and the one-time key when the operation ends. The phone's answer, if it is
   logged anywhere (bot updates, the agent's transcript), is useless without the erased one-time
   key.
3. **No repeat.** Each answer is bound to its request id and one-time key, and the phone refuses
   a request id it has seen. A turned agent can only ask again; the phone then shows the item
   again and the owner decides again.
4. **No readable history on the host.** Journal entries are encrypted to the phone key; the host
   keeps the hash chain only (ADR-0012, decision 9). The readable journal is in the Mini App.
   What the agent itself wrote about a task in its own memory (for example "logged in to the
   bank") is outside Stash; ADR-0008 keeps values and handles out of it.
5. **Artifacts made with a secret** (site sessions, cookies, OAuth and refresh tokens, API
   tokens minted with a root credential) are the main residue. Rules:
   - fill into a target on the owner's device (the phone's browser, the owner's computer) when
     the task allows, so the session lives there and not on the host;
   - on the host, use a browser profile made for the task in memory-backed storage and deleted
     after it; log out at the end where the site allows;
   - prefer short-lived tokens; revoke what the task minted when it ends;
   - the journal records which session or token a release produced, so the owner can revoke it.
   A session left on the host is as good as the password until it expires; Stash cannot make it
   otherwise.
6. **Persistence is not closed on one ordinary server.** A turned agent with root can replace the
   broker, its unit, its libraries or the kernel, or run a fake broker in its place, and wait
   for the next approval; the phone then sends the item key to that broker. Assessed fixes:
   - *The phone checks the broker's hash.* The broker reports its own hash, so a replaced one
     lies. Without hardware attestation this proves nothing. Not taken.
   - *Read-only image* (dm-verity root, immutable `/usr`). Root can still bind-mount over it,
     change units in `/etc`, start another process on the broker's socket, or boot something
     else, unless the boot chain is verified. It also stops the agent from installing packages,
     which the owner's root decision allows. Not taken alone.
   - *Measured boot and TPM.* Secure Boot, a signed kernel with `lockdown=confidentiality`,
     dm-verity for the broker's files, `kernel.yama.ptrace_scope=3`, and a broker identity key
     sealed to the TPM's PCRs and locked after the broker unseals it at boot; the phone pins that
     identity key. This closes a replaced broker across reboots and memory reads at run time,
     short of a kernel exploit. It needs a TPM and boot control the reference host does not have,
     and it takes root over that part of the host away from the agent: a second trust domain on
     the same machine, in effect a second server. Possible on owner hardware later; not for the
     reference host.
   - *Confidential VM with attestation.* A second machine by another name. Not taken.
   What remains and is stated to the owner: after the agent is turned, every later approval may
   go to a planted broker. The loss is limited to the items the owner approves after that moment;
   owner-only items stay on the phone; a reboot does not clear the plant.
7. **Detection, not prevention.** The Mini App shows every request with the item, the stated
   purpose and the time, and keeps its own journal on the phone. Unexpected requests (at night, an
   item the task does not need) are the owner's signal to refuse and to reinstall the host. Root
   can stay quiet, so silence is not proof.
8. Comparison with the main variant:

   | Property | Main variant (ADR-0003: agent may be malicious at any time) | One-server variant (this ADR: clean at approval) |
   | --- | --- | --- |
   | Second machine needed | no | no |
   | Key that opens values, at rest on the host | none | none |
   | Owner-only items (recovery codes, documents) | never on the host | never on the host |
   | Value used on the host, during the use | readable by the agent | safe: the agent is clean then |
   | Values of past uses, after the agent is turned | the agent may have kept them when it saw them | no trace: erased keys, no plaintext anywhere (decisions 1, 2) |
   | Repeat a past release | needs a new tap on the phone | needs a new tap; recorded answers are useless (decision 3) |
   | History of releases on the host | ciphertext journal | ciphertext journal (decision 4) |
   | Sessions, cookies, tokens made with a secret | the agent can keep or reuse them | remain until they expire or are revoked; reduced by decision 5, not closed |
   | Planted broker waiting for the next approval | not distinguished: the agent is assumed malicious anyway | not closed on an ordinary server (decision 6); limited to later approvals |
   | What the owner is told | "the assistant gets a value only for a use you approve, and may read that value" | "a clean assistant leaves no trace; a turned one gets only what you approve after it was turned" |
   | Extra cost over the main variant | - | broker hygiene (decision 1), task browser profiles, phone-side journal |

## Options considered

- **Keep only the main variant.** Honest, but under-claims what the design gives against the
  common case (a clean agent turned later). Not taken; both are stated.
- **Long-lived unlocked broker** (keys in memory for days). A turned root reads every value from
  memory. Not taken; at most the owner's short window per class (ADR-0009).
- **Closing persistence with TPM and measured boot now.** No TPM on the reference host, and it
  conflicts with the agent's root. Recorded as a later option for owner hardware.

## Consequences

- The variant needs no extra machine and no extra trust root; it adds broker hygiene and the
  task-profile rule for fills on the host.
- The persistence hole is written into the status output and the onboarding text, not hidden.
- If the owner later runs Paseka on hardware with a TPM, decision 6's measured-boot path can be
  reopened as a new ADR.

## Questions for the owner

1. Accept this variant as the claim for the reference installation, next to ADR-0003's?
2. Accept that persistence (decision 6) stays open on the reference host?
3. For fills on the host: always a task browser profile, deleted after the task (sites ask to log
   in each time), or keep a persistent profile for some sites?
