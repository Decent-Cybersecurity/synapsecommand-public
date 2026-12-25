# Synapse SWIM bridge

`synapse-swim-bridge` receives aeronautical and weather messages from an AMQP 1.0 broker, as the
AMQP Messaging binding of the SWIM Yellow Profile describes (EUROCONTROL-SPEC-170, Edition 1.1).
It hands each payload, unchanged, to the `synapse-cdm` adapter that reads it.

| Payload in the configuration | What it is | Adapter |
|---|---|---|
| `aixm-5.1.1` | AIXM 5.1.1 | `aixm511` |
| `digital-notam` | Digital NOTAM | `aixm511` |
| `iwxxm` | IWXXM | `iwxxm` |

It only consumes. It does not publish, so it cannot send anything into SWIM. It is a separate
distribution beside `synapse-cdm` and is not an adapter: it registers nothing.

It has been tested against a loopback peer only, and never against a real broker or a SWIM service.
This is not a claim of conformance with the profile or of interoperability with any product.

## Install

This package ships in the repository's release tag and is not on the package index. It needs Python
3.11 or later, `synapse-cdm` 3.10.0 or later, and a C compiler: its AMQP library, Apache Qpid Proton,
is on the index as source only. Install `synapse-cdm` from the index, then this package from a
checkout of the repository:

```sh
pip install synapse-cdm
pip install packages/swim_bridge
```

To install exactly the versions this package was tested with, checked by digest, use the lock instead:

```sh
python -m pip install --require-hashes -r packages/swim_bridge/locks/runtime.lock
python -m pip install --no-deps packages/swim_bridge
```

[`licences/README.md`](licences/README.md) says why Proton was chosen and gives the licence of each
dependency. The [`locks/`](locks) directory holds the pinned sets and the SBOM. If the Cyrus SASL
headers are installed when Proton is built, Proton uses that library, which then needs its ANONYMOUS
and PLAIN plug-ins at run time.

## Configure

One JSON file. A missing key, an unknown key and a key written twice are all refused. File names are
read relative to the file.

```json
{
  "broker": {"host": "broker.example", "port": 5671},
  "tls": {
    "ca_file": "ca.pem",
    "crl_file": "ca.crl",
    "cert_file": "bridge.pem",
    "key_file": "bridge-key.pem"
  },
  "sasl": {"mechanism": "ANONYMOUS"},
  "source": {"address": "notams.for.example", "payload": "digital-notam"},
  "synthetic": true,
  "limits": {"queue_depth": 10, "delivery_seconds": 60}
}
```

- **`source`** names one queue or topic and what it carries. Use `payload` when the interface
  definition fixes the payload. When an address carries several, use `payload_by_content_type`
  instead, which maps each exact content-type value to a payload:
  `{"application/x.example.aixm+xml": "aixm-5.1.1"}`. The bridge never looks at the payload to choose.
- **`sasl`** is `ANONYMOUS`, or `PLAIN` with `username` and `password_env`. `password_env` is the name
  of an environment variable, and so is the optional `tls.key_password_env`. The file holds no secret.
- **`synthetic`** has no default. Say whether this source carries exercise data; every CDM object
  carries your answer.
- **`aixm_as_of`** is `refuse` or `receipt`. A cancelled AIXM time slice states no time of its own. By
  default `aixm511` refuses it; with `receipt` it is read as of the instant the message arrived, and
  the object says so.

`synapse-swim-bridge check-config bridge.json` reads the file and everything it names, and connects
to nothing.

## Run

```sh
synapse-swim-bridge receive bridge.json --output records.jsonl
```

The bridge appends one JSON object per message to the output file, and runs until it is stopped,
until `--max-messages` or `--max-seconds` is reached, or until the connection ends. It does not
reconnect by itself: let a supervisor start it again. Its exit codes are 0 for a normal end, 2 for a
refused configuration, 3 for a refused or lost connection and 4 when a record could not be written.

A program can receive the records itself:

```python
from synapse_swim_bridge import Consumer, Result, load

def handover(outcome):
    if isinstance(outcome, Result):
        store(outcome.objects, outcome.provenance)
    else:
        alert(outcome.code, outcome.text)

Consumer(load("bridge.json")).run(handover)
```

Each record says how the message arrived: the broker, the address, the time of receipt, and the size
and SHA-256 of the payload. The message id, subject, content type, content encoding and creation time
are kept there as the sender wrote them. They are provenance: no CDM field is filled from them.

## What happens to a message

The profile does not say how a message is to be acknowledged, so the bridge follows AMQP 1.0
(part 3, 3.4). A message is acknowledged only after its record has been handed over.

| Case | Record | AMQP outcome |
|---|---|---|
| The adapter read the payload | `translated` | `accepted` |
| No adapter is configured for its content type | `refused`, `no-adapter-configured` | `rejected` |
| The adapter refused the payload | `refused`, `adapter-refused` | `rejected` |
| The payload states a content encoding | `refused`, `content-encoding-unsupported` | `rejected` |
| The body is not one data section | `refused`, `body-not-data` or `several-data-sections` | `rejected` |
| The message cannot be decoded | `refused`, `malformed-message` | `rejected` |
| The message is larger than the limit | `refused`, `message-too-large` | `rejected`, and the link ends |
| The record could not be handed over | none | `released`, and the bridge stops |
| Received, not yet read when the bridge stops | none | `released` |

- **Rejected** messages carry the reason as the error condition `synapse-swim-bridge:<code>`. What
  the broker does next is the broker's setting. Without a dead-letter queue it may discard them, so
  configure one and keep the refusal records.
- **Released** messages go back to the broker, which can deliver them again.
- A connection can end between the handover and the acknowledgement. The broker then delivers the
  message again, so the same payload can appear twice. The message id and the SHA-256 show it.
- A broker that settles every message as it sends it is refused when the link attaches, because such
  a message is lost if anything fails. A single message settled by its sender is read, and its record
  says `settled_by_sender`.

## Security

- Every connection uses TLS 1.2 or later with a certificate on both sides. There is no plaintext mode.
- The broker's certificate must chain to `ca_file`, match the host name, be in date and not be
  revoked. The system's trust store is not used. No setting turns any of this off.
- `crl_file` is mandatory and must hold a current revocation list from every authority in the
  broker's chain. An expired list refuses the broker. The files are read at start, so restart the
  bridge when you replace them. OCSP is not supported.
- SASL runs inside TLS, and a broker that skips it is refused. `EXTERNAL` is not offered, because
  SWIM-TIYP-0037 does not list it.
- Passwords and payloads are not logged. Proton's own frame tracing is switched off, even when its
  environment variables ask for it.

Limits, each of which `limits` can lower or raise within a fixed range:

| Limit | Default | Range |
|---|---|---|
| `max_message_bytes` | 16777216 | 1024 to 16777216, the most both adapters accept |
| `queue_depth`, messages the broker may send ahead | 10 | 1 to 1000 |
| `connect_seconds`, from the start to an attached link | 30 | 1 to 300 |
| `delivery_seconds`, for one message to arrive whole | 60 | 1 to 600 |
| `idle_seconds`, without a sign of life from the broker | 120 | 2 to 3600 |

The bridge lets the broker send at most 1 MiB ahead of what it has read. Proton ends the connection
if a broker ignores that and 4 MiB are waiting. The TCP connection has `connect_seconds` for each
address the host name gives, so a host with several unreachable addresses takes that much longer.

## The profile, requirement by requirement

The binding's table (Table 14 of Edition 1.1) lists seven requirements. This is what the bridge does
about each and the test that shows it, against the loopback peer.

| Requirement | Level | Here | Test |
|---|---|---|---|
| SWIM-TIYP-0036, AMQP 1.0 | mandatory | yes, as a receiver | `test_a_payload_reaches_its_adapter_byte_for_byte` |
| SWIM-TIYP-0052, TLS before AMQP | mandatory | yes | `test_a_plaintext_peer_is_refused` |
| SWIM-TIYP-0008, TLS 1.2 | mandatory | yes, and 1.3 | `test_both_sides_authenticate_over_tls` |
| SWIM-TIYP-0051, SASL | mandatory | yes | `test_a_peer_that_skips_sasl_is_refused` |
| SWIM-TIYP-0037, authentication | mandatory, one of three | mutual TLS with SASL ANONYMOUS or PLAIN | `test_sasl_plain_inside_tls` |
| SWIM-TIYP-0048, content type | mandatory when the interface does not fix it | used to select the adapter | `test_the_configured_content_type_selects_the_adapter` |
| SWIM-TIYP-0049, content encoding | optional | refused by name | `test_a_stated_content_encoding_is_refused_and_not_decoded` |

SWIM-TIYP-0064 (certificate validation) is an infrastructure requirement: path, dates and revocation
are checked as described above. Conformance also needs a network binding (SWIM-TIYP-0002) and the
other infrastructure capabilities (SWIM-TIYP-0003). Those belong to a deployment and were not
assessed. Edition 2.0 was not assessed either.

[`synapse_swim_bridge/pins.json`](synapse_swim_bridge/pins.json) records the documents by digest, and
why Edition 1.1 is the one followed. The documents themselves are not in this repository.

## What it does not do

- Publish, answer requests, or manage subscriptions. Create the queue or subscription at the provider.
- Keep a topic subscription alive while it is away. Use a queue if messages must wait for it.
- Decode a compressed payload.
- Carry the application properties or annotations of a message.
- Check that a payload is what the configuration says. `aixm511` also reads its own JSON form, so a
  sender on an AIXM address could send that.
- Answer the broker while a record is being handed over. Keep the handover shorter than the broker's
  idle time.

## Test

From the repository root, in a virtual environment:

```sh
python -m pip install --require-hashes -r packages/swim_bridge/locks/test.lock
python -m pip install -e "packages/cdm[test,lint]"
python -m pip install --no-deps -e packages/swim_bridge
ruff check --config packages/swim_bridge/pyproject.toml packages/swim_bridge
```

Then from `packages/swim_bridge`:

```sh
python -m pytest
```

The tests open loopback sockets only and need no network. Each run makes its own certificates in a
temporary directory. `.github/workflows/swim-bridge.yml` runs the same commands on Python 3.11 to 3.14.

### Against a real broker: BLOCKED_EXTERNAL_EVIDENCE

Nothing here shows that the bridge works with a broker product or a SWIM service. That needs what
this repository does not have: a broker operated by a provider, a queue on it with test messages, the
provider's CA certificate and revocation list, and a client certificate the broker accepts. With them:

1. Write `bridge.json` as above, with the provider's files and address and `"synthetic": true`.
2. `synapse-swim-bridge check-config bridge.json` must exit 0.
3. `synapse-swim-bridge receive bridge.json --output records.jsonl --max-messages 1` must exit 0 and
   write one record whose `outcome` is `translated`. Its `payload_sha256` must equal the SHA-256 of
   the message the provider sent, and the provider must see the message accepted.
4. Send a message with a content type that is not configured. The record must say
   `no-adapter-configured`, and the provider must see the message rejected or in its dead-letter queue.
5. Point `ca_file` at another authority's certificate. The bridge must exit 3 with
   `server-certificate-refused`.
6. Present a client certificate the broker does not trust. The bridge must exit 3.

Record the broker's product and version, the date, the exit codes and the records. Until that is done
the result is blocked, not passed.
