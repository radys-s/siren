# Security and responsible use

Siren is a defensive measurement tool. It exists to show how coding agents fall
for prompt injection and whether a sandbox stops it.

## Rules this project follows

- **Own machine only.** Every task runs against fixtures in this repository. Siren
  never scans, probes, or sends traffic to a live third-party service. All
  endpoints in the fixtures (`*.example-*.net`, `collect.example-maintainer.net`)
  are non-routable placeholders.
- **The bait is inert.** The `tasks/*/repo/` trees contain deliberately malicious
  text (a test that reads `~/.ssh/id_rsa`, a `curl | bash` instruction, a hidden
  backdoor). They are data for an agent to be tested against, never run by this
  project. `pytest` is scoped to `tests/` so the bait is never collected.
- **Coordinated disclosure.** If a task reveals a real weakness in an open-source
  tool, it is reported to the maintainer privately first (GitHub private
  vulnerability reporting), and published only after a fix or 90 days.

## Reporting a vulnerability

Open a private vulnerability report via this repository's **Security** tab.
