# ADR-0006: Owner access from the phone: Telegram Mini App with a second factor

Status: Proposed
Date: 2026-11-29

## Context

- The owner talks to the assistant in Telegram and wants a Mini App, ideally with biometrics, to
  see and manage secrets from the phone.
- paseka-gate already plans a Mini App with `initData` verified on the server and, in its MVP,
  a PIN as the strong step (Argon2id, 5 wrong tries freeze for 15 minutes; gate ADR 0015).
  Biometrics and passkeys come later there.
- Telegram's BiometricManager (Bot API 7.8+) unlocks a token kept in the device's secure storage.
  It proves "someone touched this phone's sensor", so it is a factor only together with a
  server-side check ([landscape](../research/landscape.md), section 3).
- A revealed value is rendered inside Telegram's WebView.

## Decision

1. The owner's front is a Telegram Mini App served by sekretnitsa (or through paseka-gate's Mini
   App host, see ADR-0002).
2. Every request carries `initData`, verified on the server (HMAC with the bot token, or the
   Ed25519 third-party signature) with a freshness limit; the Telegram user id must be the
   owner's.
3. Second factor in the MVP: a PIN, hashed with Argon2id on the server, 5 wrong tries freeze the
   factor for 15 minutes, the same policy as paseka-gate. A session after the PIN lasts minutes,
   not days.
4. Later: biometrics (BiometricManager token in device secure storage, checked by the server) and
   passkeys (in an external browser). The PIN stays as fallback.
5. Reveal: value hidden by default, shown on tap, auto-hidden after a short timeout; copy puts it
   on the clipboard and clears it after a timeout where the platform allows. Values never go into
   chat messages, bot logs or server logs.
6. In the Mini App the owner can: browse handles, reveal, add or edit an item (typed into the
   Mini App, sent straight to the broker), create and revoke grants, read the journal.

## Options considered

- Reveal in chat after a code: the value stays in chat history and on Telegram's servers. Not
  taken.
- Biometrics required for v1: closest to the owner's wish, but Telegram biometrics alone is a
  device check; it needs the server-side token flow and device support work. Proposed for after
  the MVP.
- A separate native app: more control, much more work. Not taken.

## Consequences

- Same approval UX as paseka-gate; the PIN may be shared with it (one factor to remember) if the
  owner wants.
- Telegram sees the Mini App traffic metadata and renders values; that is accepted (ADR-0003, A9).

## Questions for the owner

1. Is a PIN enough for v1, or is biometrics required before first use?
2. One PIN shared with paseka-gate, or a separate PIN for sekretnitsa?
