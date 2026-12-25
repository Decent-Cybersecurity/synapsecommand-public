# Malformed cat063 payloads — every one synthetic, every one refused

These are **not fixtures**. The harness selects files that are immediate children of the fixture
directory, so checks A–F never see them. The Synapse Conformance Suite's check H (§21) reads them:

```bash
synapse conformance run --adapter cat063 --require H
```

Each must be REFUSED: an exception other than `SystemExit`, `KeyboardInterrupt`, `MemoryError` or
`RecursionError`, inside the time bound, returning no object.

| Payload | What is wrong with it |
|---|---|
| `truncated_payload.cat063` | a data block cut off inside its record |
| `declared_length_longer_than_the_block.cat063` | §21's `invalid length`: LEN declares 65 535 octets and the block is shorter |

Both are cut or corrupted from this directory's own synthetic payloads by `../spec/build_fixtures.py`.
