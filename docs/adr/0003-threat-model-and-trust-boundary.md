# ADR-0003: Threat model: the agent is the adversary; the owner's phone holds the keys

Status: Proposed
Date: 2026-11-29

## Context

- Paseka's engine runs without a sandbox by default and may use root through `sudo`
  ([pasekahq/paseka ADR-0117](https://github.com/pasekahq/paseka/blob/main/docs/architecture/adr/0117-engine-sandbox-optional.md)).
  The owner accepted that a prompt injection can then reach root.
- So the threat is the assistant itself, turned by injected text (mail, web pages, documents,
  peer messages). On its host it can read every file, every process's memory and every
  credential, including its own bot's token, and run any code as any user.
- The owner set two requirements: a second server must not be required, and the agent must not
  have access to the secrets. Ideally only Telegram's servers and the owner's phone take part.
- The earlier version of this ADR had two profiles: `co-located` (protects against accidents and
  injected tool use, not against the agent) and `separated` (needs another host or VM). The
  first does not meet the second requirement, the second breaks the first.
- Live tests and a client source check
  ([telegram-approval](../research/telegram-approval.md)) show what Telegram gives and what it
  does not: a bot token lets its holder choose the code its Mini App buttons open and forge
  HMAC-checked `initData`; signed `initData` is not an approval; Mini App SecureStorage and the
  BiometricManager token on Android and iOS are keyed by account and bot and unreadable through
  the Bot API; the Mini App URL set in BotFather cannot be changed through the Bot API.

## Decision

1. **Adversary.** The agent, at any moment, with: root on its host; every credential there,
   including its bot's token and the owner's tokens the assistant uses (GitHub, Cloudflare and
   so on); the power to send any message or button from its bot, change its menu button and
   settings, and turn its bot into a manager of new bots.
2. **What the adversary does not have**, and the install checks and states:
   - the owner's personal Telegram session (never on the agent's host);
   - the token of the confirmer bot (ADR-0006), which is created by the owner in BotFather and is
     not a managed bot of the agent's bot;
   - the owner's phone and its Keychain or Keystore.
3. **Trust roots:** the owner's phone with the official Telegram app, Telegram's servers, the
   confirmer bot's Mini App code pinned by its BotFather URL (ADR-0006), and the owner's offline
   recovery key (ADR-0012).
4. **Key rule.** No key that decrypts a secret value is ever on the agent's host at rest. Each
   value has its own item key; item keys are wrapped to a key that lives only on the owner's
   phone (and to the offline recovery key). The host keeps ciphertext, wrapped keys and public
   keys (ADR-0012).
5. **Owner-only items** (recovery codes, documents, cards, anything never used by the agent) are
   decrypted only on the phone, never on the host.
6. **Items used on the host** (fill, inject, process release; ADR-0004, ADR-0005) are unwrapped
   for one operation after the owner approves it on the phone; the phone shows which item it
   unwraps. While that operation runs, the plaintext is in a process on the host.
7. **The honest ceiling.** An agent that is malicious at the moment of a use reads the value of
   that use. No Telegram feature changes this on a host where the agent is root. The design
   limits the loss to the items the owner approves, one by one, and keeps owner-only items out
   of reach. A weaker model, where the agent is clean at the moment of approval and turned
   later, gets more guarantees: ADR-0013.
8. **No second machine is required.** A `separated` install (the broker on a machine or VM where
   the agent is not root) stays possible as an option; it is not the default and not required.
9. Attacks and what stops them:

   | # | Attack | This design |
   | --- | --- | --- |
   | A1 | Value lands in model context, chat, logs, traces or memory by accident | stops (ADR-0004) |
   | A2 | Injected text makes the agent call a tool to read a value | stops (no such tool, ADR-0004) |
   | A3 | Injected text makes the agent fill a login into an attacker's site | limits (origin bound to the item; the phone shows the item) |
   | A4 | Injected text makes the agent send a value outward | limits (paseka-gate `VaultSecret` detector, ADR-0008) |
   | A5 | Root reads the store, keys or backups on the host | stops: only ciphertext and keys wrapped to the phone |
   | A6 | Root dumps the whole vault | stops: each item needs its own approval on the phone |
   | A7 | Root reads a value the owner approved for use on the host, during that use | does not stop (decision 7) |
   | A8 | Forged Mini App request or `initData` | stops: approval is a phone key, not `initData` |
   | A9 | The agent points a Mini App at its own code (menu button, buttons, a managed bot) | stops for the confirmer bot: its token and URL are out of the agent's reach, and storage belongs to the bot |
   | A10 | The agent asks the owner to "set up again" and gets a new phone key it chose | limits: the Mini App never takes a key from a bot request; a new key needs the owner's ceremony (ADR-0006) |
   | A11 | Root plants a changed broker and waits for the next approval | same as A7 in this model; see ADR-0013 |
   | A12 | Root deletes ciphertext, the journal or the backups on the host | does not stop; offline backups and the recovery key restore (ADR-0012) |
   | A13 | Stolen unlocked phone | limits (a local PIN on the key by default, biometrics if the owner turns them on, ADR-0006) |
   | A14 | Telegram or its client sees a value shown on the phone | does not stop; accepted |

10. Out of scope: a compromised phone or Telegram app, Telegram itself, the host's provider or
    hypervisor, a Mini App host that serves other bytes than the pinned ones, a compromised
    Vaultwarden server.

## Options considered

- **`co-located` and `separated` profiles** (the earlier version). `co-located` gives the agent
  everything; `separated` needs a second machine. Not taken as the frame; `separated` stays an
  option (decision 8).
- **A Mini App with its back end on the agent's host.** The agent runs the back end and holds
  the bot token; tests L1, L4, L5. Not taken.
- **A signature-only approval** (phone signs, host checks). The agent runs the check on its own
  host and can skip it. Taken only for the journal (non-repudiation), not for secrecy.
- **A confirmer bot with its own back end.** The back end needs a server; on the agent's host it
  is the agent's. Taken without a back end (ADR-0006).
- **Approval from the owner's personal account, secret chats, Telegram Passport, CloudStorage.**
  See the research note; none keeps a key off the agent's host. Not taken.
- **Remote attestation of the broker** (TPM, measured boot). The reference host has no TPM, and
  it would take root away from the agent on that host. See ADR-0013.

## Consequences

- The promise to the owner changes from "protects against accidents, not against the assistant"
  to: the assistant cannot read the vault, cannot dump it, cannot read owner-only items, and
  gets a value only for a use the owner approves on the phone, item by item.
- Every use of a value on the host needs a tap on the phone, unless the owner chooses a time
  window for a class of items (ADR-0009). A window keeps item keys in memory and weakens A6 and
  A7 for that class.
- Approvals work only from Android and iOS: Telegram Desktop and the web clients have no
  SecureStorage and no biometrics.
- Long-running service credentials that a process holds all the time (the bot token, provider
  keys) cannot be approved per use; for them Stash stays accident protection (ADR-0005).
- Losing the phone, or Telegram's local data, loses the phone key; recovery goes through the
  offline key (ADR-0012).
- The release API needs no public endpoint on the host: a request and an answer can travel as
  Telegram links (ADR-0006).

## Questions for the owner

1. Accept the adversary (decision 1) and the trust roots (decision 3), in particular that the
   owner's personal Telegram session is never on the agent's host?
2. Accept the ceiling (decision 7): a value used on the host is readable by an agent that is
   malicious at that moment?
3. Which claim do we show users: this model, or the weaker one of ADR-0013, or both with a
   table?
4. Resolved on 2026-11-29: biometrics on the phone key are optional. The default is a local PIN
   and a tap; biometrics are turned on by the owner if wanted (ADR-0006, decision 3).
