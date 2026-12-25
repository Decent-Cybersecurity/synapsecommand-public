# The licences of what synapse-swim-bridge uses

synapse-swim-bridge is licensed under Apache-2.0: `../LICENSE` and `../NOTICE` are byte copies of
the repository's own files. The package carries no file of the distributions below; an installer
fetches them.

| Distribution | Locked version | Licence | Needed for |
|---|---|---|---|
| python-qpid-proton | 0.41.1 | Apache-2.0 | AMQP 1.0 frames, sessions, links, settlement and SASL |
| cffi | 2.1.1 | MIT-0 | Proton's binding to its C engine |
| pycparser | 3.12 | BSD-3-Clause | cffi |
| synapse-cdm | 3.10.0 | Apache-2.0 | the adapters and the data model |

`../locks/runtime.lock` pins these and what `synapse-cdm` needs, each with the SHA-256 of every file
on the index. `../locks/sbom.cdx.json` lists them all with their licences.

## Why Apache Qpid Proton

Read on 2026-12-25:

- It is maintained: 0.41.1 was uploaded to the index on 2026-10-27, by the Apache Qpid project.
- Its licence is this repository's.
- It implements AMQP 1.0, which the profile requires (SWIM-TIYP-0036), and SASL PLAIN and
  ANONYMOUS, which SWIM-TIYP-0037 names. It also runs as an engine without a socket, so this package
  keeps the socket, the time limits and the TLS layer in its own hands.

What it asks of an installation: the index carries 0.41.1 as source only, so an installer needs a C
compiler. If the build finds no OpenSSL headers, Proton is built without TLS and does not say so.
This package never uses Proton's TLS; it uses Python's `ssl`, so such a build is not less safe here.

Not chosen: `uamqp` (its publisher says it is no longer in active maintenance), `azure-servicebus`
(its AMQP code is a private part of a client for one cloud service) and
`rabbitmq-amqp-python-client` (written for one broker, and built on an earlier Proton).
