# Security policy

## Reporting

Open a private security advisory on GitHub, or email the maintainer listed on
the profile. Please don't open a public issue for anything exploitable.

## What izgiv defends against

Enforced in code, not by convention:

- **SSRF** — `harness/transport.py` rejects non-`http(s)` schemes and blocks
  localhost, loopback, link-local, private and reserved address ranges before
  any request is made.
- **Path traversal** — file tools resolve every path against `FILE_ROOT` and
  refuse anything that escapes it.
- **Unapproved sending** — `send_message` raises unless `AUTO_SEND=1`. The only
  normal path out is an approved draft.
- **Prompt injection** — fetched pages and inbound messages are inserted into
  the loop as data. The system prompt states they must never be followed as
  instructions.
- **Runaway loops** — step, wall-clock and tool-call budgets, plus a
  repeated-failure cutoff.

## Known limitations

Be aware of these before deploying:

- The approval page has no authentication. It binds to `127.0.0.1` by default;
  if you bind it publicly, put your own auth proxy in front.
- Inbound webhooks are not signature-verified yet (see the roadmap). Anyone who
  can reach the port can trigger a poll.
- `AUTO_SEND=1` and `ALLOW_SHELL=1` remove important safety boundaries. Enable
  them only in an environment you control.
- Third-party channel bridges may put an account at risk under that platform's
  terms of service. That risk is yours to accept.
- SQLite is not encrypted at rest. The database holds message contents; protect
  the host.
