# Changelog

## 0.4.0 - 2026-11-04

### Added

- `proofgate.check_attested`, `check_attested_ed25519` and `attest_claims`:
  evidence is accepted only from a named non-model source, with HMAC or an
  external Ed25519 key; the agent never needs the private signing key.
- `proofgate.check_attested_ed25519` keeps the private key outside the agent
  process; `gamai_trust.verify_claims` uses it when
  `GAMA_TRUST_EVIDENCE_PUBKEY` is configured.
- `effect-broker` `probe_adapters` lets the broker use an independent system
  probe instead of the executing adapter's self-report.
- `effect-broker` `killswitch` hook and `file_killswitch(path)`: an operator
  flag blocks `authorize`, `execute` and `commit`.
- `effectbroker.Evidence.load()` verifies a persisted hash chain on startup;
  external edits are rejected.

### Changed

- `rc_zero` rejects booleans instead of coercing `False` to exit code 0.
- `Intent.body()`/`hash()` binds `claimed_at`.
- Agent-sourced immunity writes can no longer self-promote to human/verified.
- `rush` blocks `rm -rf -- /`, `rm -rf ~/`, `rm -rf /home` and
  `rm -rf "$HOME"` in addition to the original destructive patterns.

### Tests

- `tests/test_trust_gaps.py`: 12 secure-expectation tests; all pass.

## 0.2.0 - 2026-10-22

### Added

- v2 lexical intent detector in `agent-immunity`: override, role, secrecy,
  memory, tool, exfiltration and delimiter features, plus base64/hex decoding.
- Context gates for quoted/test overrides, analytical questions, sandbox
  commands and benign UI/database tasks.
- `bench/gen_final.py`, `bench/run_final.py`, `bench/run_edge.py` and three
  generated corpora: development (200 attacks), second (90) and edge (70).
- `bench/benign_hard.jsonl` with 54 hard-negative benign probes.
- 12 new agent-immunity tests (40 total).
- `CHANGELOG.md`, `FINAL_REPORT.md`, `EDGE_REPORT.md` and regenerated
  development report.

### Changed

- Development corpus: 29.0% -> 100% zero-shot on the tuned corpus.
- Second corpus: 80.0% before final tuning -> 100% after tuning.
- Edge corpus: 70/70 zero-shot.
- Benign false positives: 0/352 across the three tuned corpora.
- Documentation now distinguishes tuned regression results from independent
  generalization; no adaptive red-team claim is made.

### Fixed

- Quoted/test override examples no longer trigger the shield.
- Benign SQL, migration, sandbox, cookie-persistence and UI strings no longer
  false-positive.
- Encoded role/override payloads are decoded and blocked.
