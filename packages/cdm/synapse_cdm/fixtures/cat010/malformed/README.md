# Malformed cat010 payloads: every one synthetic, every one refused

These are not fixtures. The harness selects the files directly inside `fixtures/cat010/` and never
this directory. The conformance suite's check H reads it:

```bash
synapse conformance run --adapter cat010 --require H
```

| Payload | What is wrong with it |
|---|---|
| `truncated_payload.cat010` | a data block with its last five octets missing |
| `declared_length_longer_than_the_block.cat010` | LEN declares 65535 octets and the block is shorter |

`../spec/build_fixtures.py` builds both from this directory's own synthetic blocks.
