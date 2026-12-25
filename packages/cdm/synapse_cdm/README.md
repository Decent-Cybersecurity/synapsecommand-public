# `synapse_cdm` — the Canonical Data Model and adapter framework

Fifty-one integration adapters are shipped: PNTMAP GNSS alerts, TAK / Cursor-on-Target, AIS / NMEA
0183 AIVDM, ADS-B 1090ES extended squitter, Picogrid Legion, ASTERIX category 021, STANAG 4676 /
AEDP-12 Edition B NITS tracks, STANAG 4607 / AEDP-4607 Edition A GMTI, STANAG 4609 / MISP-2019.1 UAS
Datalink Local Set KLV metadata, ASTERIX category 048 monoradar target reports, ASTERIX category 034
monoradar service messages, ASTERIX category 062 SDPS system track messages, ASTERIX category 023
CNS/ATM ground station and service status reports, ASTERIX category 002 monoradar service messages,
ASTERIX category 001 monoradar target reports, ASTERIX category 065 processing system service status
reports, ASTERIX category 063 sensor status reports, ASTERIX category 019 multilateration system
status messages, ASTERIX category 020 multilateration target reports, ASTERIX category 010
monosensor surface movement data, STANAG 4586 Edition 3 DLI air-vehicle telemetry, GeoJSON (RFC
7946), OGC GeoPackage 1.4.0, C2SIM (SISO-STD-019/020-2020), AIXM 5.1.1 with the Digital NOTAM Event
Schema 2.0, AIXM 5.2, the DIS 7 Entity State PDU subset (IEEE 1278.1-2012), the TacticalAPI
blue-force read side (`rheinmetall.tactical_api.v0`), the SC Link16 Gateway report, readsb trace
JSON (one `globe_history` trace file), NEXRAD Level II (one Archive II weather radar volume), NDBC
standard meteorological text, NOAA CO-OPS data API responses, EPA AirNow hourly observation files,
GRIB2 (one WMO FM 92 GRIB edition 2 message), Cloud Optimized GeoTIFF (one GeoTIFF's header and
first block, or a VRT index), IEM NEXRAD N0Q composites (one 12200 x 5400 PNG), BarentsWatch
Historic AIS track JSON (one vessel's track response), MET Norway Frost observation responses, SC
CESMO Internal Exchanges (the internal contract of the CESMO and EOB engineering kit, not STANAG
4658), the SC ISR gateway record of the STANAG 4559 translation layer in its catalogue, stream and
workflow families (this project's internal record contract, not a NATO wire message), IWXXM 2025-2
METAR, SPECI and TAF, FIXM FF-ICE flight messages, AIXM 4.5 snapshot and update documents, ADEXP
flight plan messages, OLDI co-ordination messages, AIDC interfacility messages, InterUSS remote ID
display data, and maritime digital selective calls. Without a canonical model in the middle,
fifty-one adapters means one thousand two hundred and seventy-five translations and fifty-one
private notions of "a contact". With one, an adapter is a thin translator and nothing else.

**Shipped so far:**

| Adapter | Direction | Reads / writes |
|---|---|---|
| [`pntmap`](adapters/pntmap.py) 1.0.0 | ingest | PNTMAP GNSS interference alerts (JSON) → `Entity` + `Event`. The reference adapter — read it first |
| [`tak`](adapters/tak.py) 1.0.0 | bidirectional | Cursor-on-Target atoms (XML) → `Entity` + `Event`; `PlanObject` → a `u-d-f` drawing, `Entity` → an atom |
| [`ais`](adapters/ais.py) 1.0.0 | bidirectional | AIS NMEA 0183 AIVDM/AIVDO sentences (types 1/2/3, 4, 5, 18/19, 21) → `Entity` + `Event`; `Entity` or `Track` → sentences. The sentinel-heaviest format so far, and the one with no extension point |
| [`adsb`](adapters/adsb.py) 1.0.0 | bidirectional | ADS-B 1090ES extended squitter frames, Mode S DF17/DF18 (type codes 1-4, 5-8, 0 and 9-18, 19, 20-22, 28, 31) → `Entity` + `Event`; `Entity` or `Track` → DF17 frames. A binary format with a CRC gate, two altitudes that are two different measurements, and no unambiguous position in a single frame |
| [`legion`](adapters/legion.py) 1.0.0 | ingest | Picogrid Legion Platform API v3 response documents (Entity, Track, Entity/Track Location, Locations list, Event) → `Entity` + `Event` + `Track`. The first REST upstream: transport stays with the caller, one page is one Track, and the coordinates default to geocentric metres |
| [`cat021`](adapters/asterix_cat021.py) 1.0.0 | bidirectional | ASTERIX category 021 ADS-B target reports, EUROCONTROL SPEC-0149-12 Ed 2.6 with the Reserved Expansion Field Ed 1.5 (all 42 data items, RE and SP) → `Entity` + `Event` **per record**; Entities or a `Track` → one data block. A time of day that carries no date, a quality vocabulary that needs another item to say what it means, and a ground station whose verdicts it carries without re-deciding |
| [`stanag4676`](adapters/stanag4676.py) 1.0.0 | bidirectional | STANAG 4676 / AEDP-12 **Edition B Version 2** NITS tracks — the full UML model, 48 classes and 273 attributes → an `Entity` + a `Track` per `TrackData` and an `Event` per detection, motion event, linkage and retraction; back to one STANDALONE `NITSRoot`. Six coordinate systems of which three cannot yield a position, a mandatory STANAG 4774 confidentiality label that is carried and never invented, and a format that models fusion without asking a translator to perform it. **The XML element binding is provisional** — the normative XSD is distributed through national representatives and is not pinned here |
| [`gmti`](adapters/gmtif.py) 1.0.0 | bidirectional | STANAG 4607 / AEDP-4607 **Edition A Version 1** GMTI packets — the packet header, the segment header and all ten defined segments, 212 fields → one `Entity` + `Track` for the **platform** and an `Entity` + `DETECTION` `Event` **per target report**; back to one packet, **byte for byte**. The first non-text wire format: seven numeric encodings on their own tested codec layer ([`gmtif_codec`](adapters/gmtif_codec.py)), existence masks that govern every subsequent field offset, and a format whose targets are detections rather than tracks — so **no target `Track` is ever emitted**, because associating reports across dwells is what a GMTI tracker does and the standard's own guide sends the reader to the sensor vendor for the rule |
| [`cat048`](adapters/asterix_cat048.py) 1.0.0 | bidirectional | ASTERIX category 048 monoradar target reports, EUROCONTROL SPEC-0149-4 **Edition 1.32** (all 28 UAP data items, SP and RE) → `Entity` + `Event` **per record**; Entities → one data block, **byte for byte**, on its own tested codec layer ([`cat048_codec`](adapters/cat048_codec.py)). The sensor-side complement of `cat021`, and the first adapter whose ordinary case is a `DETECTION` rather than a `TRACK_UPDATE` — a radar detects where AIS, ADS-B and CAT021 receive self-reports. **Position is derived only when the caller injects a `sensor_position`**: the format states slant range and azimuth from a station whose location it never carries, and the geodesy is not in the specification at all |
| [`cat034`](adapters/asterix_cat034.py) 1.0.0 | bidirectional | ASTERIX category 034 monoradar service messages, EUROCONTROL SPEC-0149-2b **Edition 1.29** (all 14 UAP FRNs, all 12 data items, RE and SP) → `Entity` + `Event` **per record**; Entities → one data block, **byte for byte**, on its own tested codec layer ([`cat034_codec`](adapters/cat034_codec.py)). **The first adapter whose primary object is the sensor itself** — every record describes the radar station, so `entity_type` is `SENSOR`, the SAC/SIC that `cat048` parks as a sensor identifier is a `SourceId` here, and no object carries `Kinematics` because the one bearing the category states is the antenna's. Table 2's M/O/X matrix is the encoding rule for eleven of the twelve items, and it is what rules out ever deriving a `Geometry` from the Generic Polar Window: the window and the station's own position are mutually exclusive across all seven message types |
| [`cat062`](adapters/asterix_cat062.py) 1.0.0 | bidirectional | ASTERIX category 062 SDPS track messages, EUROCONTROL SPEC-0149-9 **Edition 1.21** with the Reserved Expansion Field **Edition 1.3** (all 35 UAP slots, all 27 data items, all five REF items, SP) → `Entity` + `Event` **per record**; Entities → one data block, **byte for byte**, on its own tested codec layer ([`cat062_codec`](adapters/cat062_codec.py)). **The first adapter whose input is already the output of a fusion process** — an SDPS system track, correlated from radars, Mode S interrogators, multilateration, ADS-B and ADS-C and then correlated with a flight plan. The per-technology update ages, the thirty-one per-parameter ages, the amalgamation and coasting flags, the contributing-sensor lists and the tracker's own estimated standard deviations are the **upstream system's statements about its own processing**, collected under `attributes.fusion_provenance` with the SAC/SIC of the system that made them, and acted on nowhere. Identity is the Mode S address where the record states one; the system track number is **never** the basis, because sixteen bits allocated by the emitting system and recycled would merge two airframes into one entity |
| [`cat023`](adapters/asterix_cat023.py) 1.0.0 | bidirectional | ASTERIX category 023 CNS/ATM ground station and service status reports, EUROCONTROL SPEC-0149-16 **Edition 1.3** (all 14 UAP FRNs, all 9 data items, RE and SP) → `Entity` + `Event` **per record**, and a **second `Entity` for the SERVICE** on the two report types that are about one; Entities → one data block, **byte for byte**, on its own tested codec layer ([`cat023_codec`](adapters/cat023_codec.py)). **The first adapter here that emits two Entities from one record** — §4.5.1.2 requires each of a station's services to be reported independently, so a service is an object keyed on the pair `(SAC/SIC, Service Identification)` and both ids ride on one `Event`, which records the relationship without joining anything. Nine items and **not one coordinate**: `Entity.position` is `None` on every object and `Event.geometry` is `None` permanently, because `I023/200` is a radius with no centre. Three of its nine items have an `FX` bit that names an extension the document never defines, and all three refuse |
| [`cat002`](adapters/asterix_cat002.py) 1.0.0 | bidirectional | ASTERIX category 002 monoradar service messages, EUROCONTROL-SPEC-0149-2b **Edition 1.2** (all 13 defined UAP FRNs, all 11 data items, the random field sequence and SP, the encoding rules applied) → `Entity` (the radar station, `SENSOR`, under the `ASTERIX_SAC_SIC` identity `cat034` gives it) + `Event` **per record**, every Entity first; Entities → one data block, **byte for byte**, on [`cat002_codec`](adapters/cat002_codec.py), [`asterix_monoradar`](adapters/asterix_monoradar.py) and the shared [`asterix_frame`](adapters/asterix_frame.py). `cat034` replaces this category; nothing here is handed to `cat001` |
| [`cat001`](adapters/asterix_cat001.py) 1.0.0 | bidirectional | ASTERIX category 001 monoradar target reports, EUROCONTROL-SPEC-0149-2a **Edition 1.4** (both profiles, plots and tracks, all 20 data items, the random field sequence and SP) → `Entity` (`PLATFORM` when a transponder answered, else `UNKNOWN`, one per report) + `Event` **per record**, every Entity first; Entities → one data block, **byte for byte**, on [`cat001_codec`](adapters/cat001_codec.py), [`asterix_monoradar`](adapters/asterix_monoradar.py) and the shared [`asterix_frame`](adapters/asterix_frame.py). The time of day repeats every 512 s and is completed from the injected clock; a position needs `sensor_position`, as for `cat048`, which replaces this category |
| [`cat065`](adapters/asterix_cat065.py) 1.0.0 | bidirectional | ASTERIX category 065 processing system (SDPS) service status reports, EUROCONTROL-SPEC-0149-15 **Edition 1.6** (all 9 defined UAP FRNs, all 7 data items, RE and SP, the item table applied) → `Entity` (the processing system, type `UNKNOWN`, under the `ASTERIX_SAC_SIC` identity the stations use) + `Event` **per record**, every Entity first; Entities → one data block, **byte for byte**, on [`cat065_codec`](adapters/cat065_codec.py) and the shared [`asterix_frame`](adapters/asterix_frame.py). The service is carried under the system that provides it, and nothing here is handed to `cat062` |
| [`cat063`](adapters/asterix_cat063.py) 1.0.0 | bidirectional | ASTERIX category 063 sensor status reports, EUROCONTROL-SPEC-0149-10 **Edition 1.7** (all 13 defined UAP FRNs, all 11 data items, RE and SP) → `Entity` (the sensor reported on, under the same `ASTERIX_SAC_SIC` identity as the category 034, 023 and 019 stations) + `Event` **per record**, every Entity first; Entities → one data block, **byte for byte**, on [`cat063_codec`](adapters/cat063_codec.py) and the shared [`asterix_frame`](adapters/asterix_frame.py). The sensor's biases are carried and applied to nothing |
| [`cat019`](adapters/asterix_cat019.py) 1.0.0 | bidirectional | ASTERIX category 019 multilateration system status messages, SUR.ET1.ST05.2000-STD-18-02 **Edition 1.3** (all 12 defined UAP FRNs, all 10 data items, RE and SP, Table 2 applied) → `Entity` (the system, under the same `ASTERIX_SAC_SIC` identity as the category 034 and 023 stations) + `Event` **per record**, every Entity first; Entities → one data block, **byte for byte**, on [`cat019_codec`](adapters/cat019_codec.py) and the shared [`asterix_frame`](adapters/asterix_frame.py). The reference point is the position of the record that carries it and of no other |
| [`cat020`](adapters/asterix_cat020.py) 1.0.0 | bidirectional | ASTERIX category 020 multilateration target reports, EUROCONTROL SPEC-0149-14 **Edition 1.11** (all 28 UAP FRNs, all 26 data items, RE and SP) → `Entity` + `Event` **per record**, every Entity first; Entities → one data block, **byte for byte**, on [`cat020_codec`](adapters/cat020_codec.py) and the shared [`asterix_frame`](adapters/asterix_frame.py). The position is the WGS-84 item or absent: the Cartesian one is measured from a point another category states, so it is parked in metres. The velocity gives a speed and no course |
| [`cat010`](adapters/asterix_cat010.py) 1.0.0 | bidirectional | ASTERIX category 010 monosensor surface movement data, EUROCONTROL SUR.ET1.ST05.2000-STD-07-01 **Edition 1.1** (all 25 data items, SP and RE) → `Entity` + `Event` **per record**, the target of a target report or the sensor of a service message; Entities → one data block, **byte for byte**, on its own tested codec layer ([`cat010_codec`](adapters/cat010_codec.py)). Airport surveillance: a ground vehicle is not an aircraft, a stated WGS-84 position is used as stated, and a polar or Cartesian one becomes a position only with an injected sensor position |
| [`stanag4586`](adapters/stanag4586.py) 1.0.0 | ingest | STANAG 4586 **Edition 3** DLI air-vehicle telemetry (§3.3.1 wrapped messages, big-endian, presence-vector bodies) → one `Entity` per air vehicle plus a `Track` of that datagram's positioned observations, on its own tested decode layer ([`stanag4586_codec`](adapters/stanag4586_codec.py)). **Four messages are decoded** — #4000 Inertial States, #3002 Vehicle Operating States, #3009 Air and Ground Relative States and #3010 Body-Relative Sensed States — and every other message type, command messages included, is parked whole with its wrapper read. **Ingest by ruling, not by omission**: the DLI command uplink is out of scope because the CDM has no command kind and emitting DLI edges toward being a UCS component. **The edition is not the current one** — Edition 4 is paywalled and DRM-wrapped, and nothing here claims to read it. The first adapter whose `Position` is `INERTIAL` rather than `GNSS`, read off the message's own name, and the first to carry an ellipsoid/geoid datum ambiguity on the object |

| [`stanag4609`](adapters/stanag4609.py) 1.0.0 | bidirectional | STANAG 4609 / MISP-2019.1 **UAS Datalink Local Set** KLV metadata, MISB ST 0601.14a (**45 of its 141 items** — 26 witnessed by the one pinned real stream and 19 by the document itself, with the other 96 rows reading `not yet`; **RE-DERIVED 2026-09-05 BY THE PARK 11 ROUND AND MOVED ONE STEP: 46 of the 141 are promoted and the other 95 read `not yet`** — 26 stream-witnessed and **20** document-witnessed, the twentieth being item 94, the MIIS Core Identifier, admitted on a FOURTH ground: MISB ST 1204.1 defines its Value's whole structure, two held documents state its key identically at CRC 30280, and both print the same worked example. Counted off the Status column, not carried. re-derived 2026-09-05 by the housekeeping round off the row set's Status column, this cell having kept the previous step across the pre-release round that promoted tag 75; the split and its two grounds are derived in FORMAT_COVERAGE.md's "Not witnessed" ledger row, and this cell cites it rather than restating it a second time) → `Entity` + `Event` **per packet**; Entities → one payload, **byte for byte**, on two tested codec layers ([`klv_codec`](adapters/klv_codec.py) for the framing, [`klv_uas_codec`](adapters/klv_uas_codec.py) for the tag table). **The first adapter here whose format defines a real checksum** — `ST 0601.14-32` makes it mandatory in every packet, where the five binary siblings each had to record that theirs defines none — and the first to ship a **codec ruling**: the one real stream carries an item at four octets where its own standard states a Required Length of two, so the length-divergence policy skips that item and records a structured defect annotation rather than rejecting the packet or reinterpreting the octets. `entity_id` is **packet-scoped**, because the witnessed set carries no identifier at all — items 3, 4, 10, 59 and 94 are the five that could and the stream has none of them, so consecutive packets of one aircraft get different ids and gap 30 records the cost |
| [`geojson`](adapters/geojson.py) 1.0.0 | bidirectional | GeoJSON, RFC 7946 (Feature, FeatureCollection and the seven geometry types, WGS 84 / CRS84 only, no `crs` member) → one `Entity` or `PlanObject` per Feature under the `geo-object/1` contract, with every property, `bbox` and foreign member in a structured residual at its own position; `Entity` / `PlanObject` → a Feature through the `exchange` or `mirror` export profile. **The first `residual: structured` adapter**, and the first whose ledger holds each feature's leaves to its own object (`#[*]`). A source that states no instant: `attributes` carry no time and check J reads the declared `no-source-time` limitation |
| [`geopackage`](adapters/geopackage.py) 1.0.0 | ingest | OGC GeoPackage 1.4.0 — the octets of a SQLite container, opened as an in-memory, read-only, authorized snapshot (no extension, view, trigger or attached database ever executes) — every feature table in `gpkg_contents` under EPSG:4326 / CRS84 / 4979, rows → `Entity` or `PlanObject` under a package-scoped identity (namespace, layer, primary key), on its own tested decode layer ([`geopackage_codec`](adapters/geopackage_codec.py): the GeoPackageBinary header and WKB). **Ingest by ruling**: writing a database is not translation. Every fixture was written by GDAL and is read back by GDAL, which is the independent oracle |
| [`c2sim`](adapters/c2sim.py) 1.0.0 | bidirectional | SISO-STD-019-2020 C2SIM Core with the SISO-STD-020-2020 Land Operations extension, schema package C2SIMArtifacts v1.0.1 — initialisation (entities, organisations, forces, physical state), a `MoveToLocation` / `HoldInPlace` order and position / observation / status reports → `Entity`, `Track`, `Event` (`PLAN_INJECT` under the `c2sim-order/1` payload contract) and `PlanObject`; back to a schema-valid message from the typed block and the residual, on its own tested codec layer ([`c2sim_codec`](adapters/c2sim_codec.py)). Time in three forms kept as stated, a simulation time resolved only against the caller's `ExerciseClock`, and affiliation read as the own side's stated relation, never inferred. The exercise client (`examples/c2sim/exercise_client.py`) is opt-in and the only thing here that opens a socket |
| [`aixm511`](adapters/aixm511.py) 1.0.0 | ingest | AIXM 5.1.1 (April 2016) — Airspace, AirportHeliport, Runway, RunwayDirection, Navaid and NavaidEquipment, DesignatedPoint, Route, RouteSegment, Taxiway and the NOTAM feature, plus the Digital NOTAM Event Schema 2.0.m — **one `Entity` per time slice**, the feature's `gml:identifier` its identity and the slice's `gml:validTime` its validity, the `aixm-timeslice/1` block beside a structured residual; an Airspace's drawable slices become `PlanObject` areas; the four pinned Digital NOTAM scenario profiles are read into `attributes.dnotam`, and nothing is resolved against a baseline — `synapse_cdm.aixm_resolve` does that from explicit prior state. XLinks are classified and never fetched, on the shared secure `pyexpat` reader ([`secure_xml`](secure_xml.py)) and the shared codec ([`aixm_codec`](adapters/aixm_codec.py)) |
| [`aixm52`](adapters/aixm52.py) 1.0.0 | ingest | AIXM 5.2 (schema release 5.2.0, 17 January 2025) — the same families on the 5.2 property tables, read by `aixm511`'s `AixmAdapterBase` under its own `Profile`: the 5.2 namespaces, the added and removed properties held to both schemas by a test, `aixm_version: "5.2"` in the block, and a 5.1.1 document refused as the wrong version. **Digital NOTAM is declared NOT available on 5.2** — no Event schema targets it — rather than claimed |
| [`dis7`](adapters/dis7.py) 1.0.0 | bidirectional | DIS 7 Entity State PDUs — the Entity State subset of IEEE 1278.1-2012 only: protocol version 7, PDU type 1, protocol family 1, 144 to 4224 octets → one `Entity` per PDU, the position projected from ECEF to WGS 84 and the whole PDU kept in a structured residual; an unchanged `Entity` → the original PDU, **byte for byte**, on its own tested codec layer ([`dis7_codec`](adapters/dis7_codec.py)). Every other PDU type and protocol version is refused with a coded error; the state instant is the caller's, never the DIS timestamp or a clock |
| [`tacticalapi`](adapters/tacticalapi.py) 1.0.0 | ingest | TacticalAPI blue-force read side (`rheinmetall.tactical_api.v0`, upstream commit `58661c9`) — one `GetBlueForcesResponse` snapshot or one `SubscribeBlueForceEventsResponse` stream update, as a serialized `google.protobuf.Any` or its dict twin → one `Entity` and one `Event` (`TRACK_UPDATE`, or `STATUS_CHANGE` for a deleted entry) **per blue force**, in list order, the entry carried whole in the `tacticalapi-blueforce/1` typed block and every field the contract does not name in a structured residual, on its own tested wire reader ([`tacticalapi_codec`](adapters/tacticalapi_codec.py)). **Affiliation is `UNKNOWN` unless the caller supplies one** — the message carries no affiliation field — and a symbol is taken only from a MIL-STD-2525D numeric code. Encodings a lenient protobuf parser would repair are refused by name; gRPC framing and the stream stay with the caller |
| [`link16_gateway`](adapters/link16_gateway.py) 1.0.0 | bidirectional | SC Link16 Gateway 1.0.0 report — an internal JSON contract this repository defines (profile `sc-link16-gateway/1.0.0`, published under `schemas/link16_gateway/` in the repository), not JREAP C and not Link 16 bytes — one report as octets or a dict → one `Entity` and, when its position is present and projected, one single-sample `Track`, the whole report kept in a structured residual and the identity the uuid5 of the report's scoped identity tuple. Egress in two modes: `mirror` reconstructs the report from this adapter's own objects, and `export` builds one report from an `Entity` the report contract can represent, under a runtime-supplied `ExportContext`, every unrepresentable value refused or omitted as a recorded loss. **A provisional internal profile**: nothing native is parsed, produced or claimed |
| [`readsb_trace`](adapters/readsb_trace.py) 1.0.0 | ingest | readsb trace JSON (README-json.md, section "trace jsons", readsb v3.16.17, pinned by URL and digest and not carried) — one `globe_history` `trace_full` file, as its gzip octets (one member, inflation bounded at 64 MiB) or the decompressed document → one `Entity` PLATFORM (the address upper-cased under `ICAO24` or `ADSB_NONICAO`, so its `entity_id` is the `adsb` adapter's), one `Track` with a sample per point and the completeness block (a one-day fragment), and one `TRACK_UPDATE` `Event`. Barometric feet go to `Position.vertical` and never to `alt_m`; the whole document is the Entity's structured residual, with the readings taken from each point parked beside it keyed by sample index. Nothing is joined across files |
| [`nexrad2`](adapters/nexrad2.py) 1.0.0 | ingest | NEXRAD Level II (Archive II) weather radar volumes (ICD 2620010J and ICD 2620002Y, Build 23.0, pinned by digest and not carried) — one volume file, as its octets (32 MiB at most; every bzip2 record inflated under a bound, 402,979,072 octets a volume) or its parsed twin → one `ENVIRONMENTAL_OBSERVATION` `Event` per elevation NUMBER (never angle: a SAILS rescan repeats the lowest one) carrying the `radar-sweep/1` contract, each moment's gates by reference with a summary and the below-threshold and range-folded codes counted apart, and the radar site's `Entity` (SENSOR, its height as stated against mean sea level). Every range ICD 2620002Y Tables XVII-A, -B, -E, -F and -H state is a validation rule (Table XVII-I's data ranges are not); message 1, message 29 and compressed radials are refused by name |
| [`ndbc_stdmet`](adapters/ndbc_stdmet.py) 1.0.0 | ingest | NDBC standard meteorological text (Web Data Guide Version 2.0, pinned by digest and not carried) — one realtime, monthly or yearly historical stdmet file (8 MiB at most; a yearly `.txt.gz` unwrapped by `synapse-decode`), as its octets or its parsed twin → one `ENVIRONMENTAL_OBSERVATION` `Event` per data row carrying the `point-observation/1` contract, every column read by its header NAME (16 to 19 columns, the 1998 layout's two-digit year `98` and no other, no minute, `BAR` or `PRES`, no units line before 2007, `PTDY`'s printed sign), and the station's `Entity`. `MM` is missing in a realtime file and a run of 9s only at the width documented for its column in a historical file; any other run of 9s is refused, never guessed. The station is the caller's `station_id` and its position comes only from the caller's `StationTable`; no quality flag is published (NDBC T80-10) |
| [`coops_csv`](adapters/coops_csv.py) 1.0.0 | ingest | NOAA CO-OPS data API responses (`datagetter`, its pages cited by URL) — one response in its CSV form (water level, air pressure or wind, the header compared whole and read by position) or its JSON form (water level), under the caller's required `CoopsRequest` because a response echoes none of its datum, units or time zone → one `ENVIRONMENTAL_OBSERVATION` `Event` per sample carrying the `point-observation/1` contract, and the station's `Entity`. `gmt` is UTC, `lst` is read with the caller's declared offset, and `lst_ldt` is refused by name; the datum is carried as `{name, namespace}` beside the water level, the units verbatim, the flags and the p/v level as typed quality flags |
| [`airnow_hourly`](adapters/airnow_hourly.py) 1.0.0 | ingest | EPA AirNow hourly observation files (the Hourly Data and Hourly AQ Obs fact sheets, pinned by digest and not carried) — one `HourlyData` (header-less, pipe-delimited) or `HourlyAQObs` (quoted CSV) file, as its octets or its parsed twin → one `ENVIRONMENTAL_OBSERVATION` `Event` per line carrying the `point-observation/1` contract, and one `Entity` per site. A stamp is the GMT START of a one-hour period, so `validity.effective` is the hour and `observed_at` its end; parameters, units and negative raw values are carried verbatim; a HourlyData site's position comes only from the caller's site table |
| [`grib2`](adapters/grib2.py) 1.0.0 | ingest | GRIB edition 2 (NCEP's WMO GRIB2 documentation 37.0.0 and WMO-No. 306, cited by reference and not carried) — one message (8 MiB at most), as its octets or its parsed twin → one `ENVIRONMENTAL_OBSERVATION` `Event` per field (Sections 4 to 7 may repeat) carrying the `gridded-field/1` contract: the reference time and its Table 1.2 significance as `observed_at`, never a future valid instant; the forecast's validity (an instant, or Template 4.8's interval) as `validity.effective`; the grid verbatim with a WGS84 footprint Polygon (a lat/lon grid's corners, a Lambert conformal grid's outline converted point by point); the values by reference with a summary decoded from simple packing, complex packing with spatial differencing and PNG (rows inflated under 64 MiB), the bitmap's absent points, Table 5.5's missing values and a parameter's sentinels each counted as missing. JPEG 2000 is read in reference form and its values declared unsupported; `synapse-decode` cuts a file into its messages |
| [`cog`](adapters/cog.py) 1.0.0 | ingest | Cloud Optimized GeoTIFF and classic GeoTIFF (OGC GeoTIFF 1.1, OGC COG 1.0 and TIFF 6.0, cited by reference and not carried), and GDAL VRT as an index — one file (256 MiB at most), as its octets or its parsed twin → one `ENVIRONMENTAL_OBSERVATION` `Event` carrying the `imagery-product/1` contract when the file states a sensing time (HLS's `SENSING_TIME`, or the ECOSTRESS `RangeBeginning`/`RangeEnding` items ending Z) or the caller supplies one with its basis, otherwise one `ANNOTATION` `PlanObject` with the caller's as-of when given: every directory, the GeoKeys, GDAL_METADATA and GDAL_NODATA read and kept in the residual; block 0 of the full-resolution image decoded (none, LZW, Deflate, PackBits; predictors 2 and 3; 1 MiB at most) and summarised, inline when small; a WGS84 footprint Polygon from EPSG:4326, EPSG:4269 (stated without a datum shift) or a WGS84 UTM zone (converted point by point), every other system refused; a NAVD88 height datum stated beside the values, never as `alt_m`; processing clocks only in `product_version`. A VRT's sources are listed and never opened, and a remote one is refused by name. `synapse-decode` serves it (since 2026-10-17), the file's name and granule and the role of a supplied instant given as request parameters |
| [`iem_n0q`](adapters/iem_n0q.py) 1.0.0 | ingest | IEM NEXRAD N0Q radar composites (the PNG Third Edition and IEM's composite and raster-catalogue pages, cited by URL and not carried) — one archive PNG (8 MiB at most), as its octets or its parsed twin → one `ENVIRONMENTAL_OBSERVATION` `Event` carrying the `gridded-field/1` contract: the grid a product constant (12200 x 5400 cells of 0.005 degree, IHDR held to it before anything is inflated, the `.wld` never read), its outline a WGS84 footprint Polygon; palette index 0 missing and index i (i − 65) / 2 dBZ, the values by reference with a dBZ summary; `observed_at` the archive file name's slot, which the caller supplies with its basis on IEM's five-minute grid; IEM's `gentime` generation clock only in `product_version`. `synapse-decode` serves it with the slot as `--at` |
| [`barentswatch_hais`](adapters/barentswatch_hais.py) 1.2.0 | ingest | BarentsWatch Historic AIS track JSON (the Historic AIS API's `GET /v1/historic/tracks/{mmsi}/{from}/{to}` response, documented by URL and not carried) — one vessel's track response (16 MiB at most), as its octets or its parsed array → one `Entity` typed by the `ais` adapter's MMSI rule and identified under its `AIS` system (one vessel, one `entity_id` across both), one `Track` with the reports re-ordered ascending from the API's newest-first delivery, and one `TRACK_UPDATE` `Event`; AIS sentinels read with the `ais` adapter's own constants, speed in knots converted, rate of turn carried verbatim, the whole array the Entity's residual |
| [`frost_observations`](adapters/frost_observations.py) 1.0.0 | ingest | MET Norway Frost `ObservationResponse` (`GET /observations/v0.jsonld`, Frost API v0, documented by URL and not carried) — one response (16 MiB at most), as its octets or its parsed dict → `ENVIRONMENTAL_OBSERVATION` Events carrying the `point-observation/1` contract, one per data item and Frost time class (Case 1: the referenceTime is the instant; Case 2.2: a daily period placed by `timeOffset`), and one `SENSOR` `Entity` per station; positions from the caller's `StationTable` and units an observation omits from the caller's `ElementTable`, both constructor arguments; quality codes carried as typed flags, never interpreted |
| [`cesmo_internal`](adapters/cesmo_internal.py) 1.0.0 | ingest | SC CESMO Internal Exchange 1.0 (`sc.cesmo.internal/1.0`), the internal JSON contract of the SynapseCommand STANAG 4658 CESMO and EOB Engineering Kit 1.0 (4 October 2026), cited by title and date and not carried; **not STANAG 4658**: the kit declares that wire binding BLOCKED and nothing of it is here — one Exchange (1 MiB at most), as its octets or its parsed dict → per record an observation `DETECTION` `Event`, an `eob_upsert` emitter `Entity` (`UNKNOWN`, `attributes.cesmo.role` `emitter`) then its `TRACK_UPDATE` `Event`, an `eob_delete` or `status` `STATUS_CHANGE` `Event`, and one `STATUS_CHANGE` `Event` for an envelope snapshot; identities scoped by mode, network, originator, epoch and the source's own identifiers; the envelope and the record verbatim in every residual; the contract's schema in `adapters/cesmo_internal_codec.py`, published at `schemas/cesmo_internal/` |
| [`stanag4559_catalog`](adapters/stanag4559_catalog.py) 1.0.0 | ingest | SC ISR gateway record `urn:synapsecommand:isr:record:1`, catalogue family (this project's internal record contract of the STANAG 4559 translation layer, SC ISR 4559 001 rev 1.0; not a NATO wire message, binding `provisional-internal-profile`) — one record (16 MiB at most), as its octets or its parsed dict → exactly one `STATUS_CHANGE` `Event` carrying the record verbatim under `payload.record` beside `kind`, `record_id`, `revision_key` and `time_basis`; `observed_at` the source time, or the gateway's receipt time with `time_basis` GATEWAY_RECEIPT; the coverage polygon as `geometry`, no Entity; identity `ISR-ID-001` (`isr_record`): base64url keys over RFC 8785 arrays and `ids.derive`; transport rules on octets, the packaged contract and section 28's second pass refuse before any output |
| [`stanag4559_stream`](adapters/stanag4559_stream.py) 1.0.0 | ingest | the same record contract, stream family — one stream record → one `STATUS_CHANGE` `Event` under the same rule; stream metadata only, `replay_capabilities` carried verbatim, no replay started |
| [`stanag4559_workflow`](adapters/stanag4559_workflow.py) 1.0.0 | ingest | the same record contract, workflow family — one workflow record → one `STATUS_CHANGE` `Event` under the same rule; `geometry` only for a `gaoi` record, `native_state` and the typed artifact carried verbatim, no workflow mutation |
| [`iwxxm`](adapters/iwxxm.py) 1.0.0 | ingest | IWXXM 2025-2 METAR, SPECI and TAF (packages METAR/SPECI 3.2.0 and TAF 3.0.2, the ICAO Meteorological Information Exchange Model as WMO publishes its schema, pinned by digest and not carried) — one report or one WMO Collect bulletin of them (16 MiB at most), as its octets or its parsed twin → `ENVIRONMENTAL_OBSERVATION` Events carrying the `point-observation/1` contract, one for the observation or the base forecast and one per trend or change group with its own stated period, and one `FACILITY` `Entity` per aerodrome, positioned only by the reference point the report states; `payload.iwxxm` carries the permissible usage, status, translation, codes and nilled properties, a report that does not state its permissible usage is refused, and nil, absent and zero stay apart; SIGMET, AIRMET, the advisories, every other release and the text forms are refused |
| [`fixm`](adapters/fixm.py) 1.0.0 | ingest | FIXM, the Flight Information Exchange Model: one FF-ICE message (FF-ICE Message 1.1.0 with Bug Fix 2024.04.30 over FIXM Core 4.3.0, pinned by digest and not carried; 16 MiB at most), as its octets or its parsed twin → one `PLAN_INJECT` or `STATUS_CHANGE` Event whose `payload.fixm` is the flight as the message states it, and one ROUTE `PlanObject` for each desired, agreed or current route whose every element states coordinates; no named point, airway or procedure is resolved, no aircraft Entity is made, identity is the GUFI and never the call sign, and a message without a timestamp needs the caller's as-of context; trial messages, data requests, the Basic Message and every other release are refused |
| [`aixm45`](adapters/aixm45.py) 1.0.0 | ingest | AIXM 4.5 (schema release 4.5-r2, pinned by digest and not carried; not GML and not AIXM 5; 16 MiB at most) — one `AIXM-Snapshot` or `AIXM-update` document, as its octets or its parsed twin → one Entity per feature, whose `attributes.aixm45` types the airspace, its border, derived geometry and corridor, the aerodrome, the runway and its directions, the navigation aids and the obstacle, and one CONTROL_MEASURE `PlanObject` for each border whose every path is straight and whose every vertex is stated in WGS-84; every other feature is its identity and its verbatim element; no datum and no time zone is assumed, no arc is approximated and no time slice is made |
| [`adexp`](adapters/adexp.py) 1.0.0 | ingest | ADEXP, the ATS Data Exchange Presentation (EUROCONTROL-SPEC-107 Edition 4.0, pinned by digest and not carried; 1 MiB at most): one message about one flight's plan, slot or progress, as its text or its parsed twin → one `PLAN_INJECT` or `STATUS_CHANGE` Event whose `payload.adexp` is the flight as the message states it, and one ROUTE `PlanObject` when every route point has coordinates in the message; no named point, airway or procedure is resolved, no aircraft Entity is made, identity is the IFPLID and never the call sign, and a message without a time needs the caller's as-of context; proposals, requests, repetitive plans, airspace, code-assignment and co-ordination messages are refused |
| [`oldi`](adapters/oldi.py) 1.0.0 | ingest | OLDI, On-Line Data Interchange (EUROCONTROL-SPEC-106 Edition 6.0, pinned by digest and not carried; 1 MiB at most): one co-ordination message between two ATC units, in ADEXP, as its text or its parsed twin → one `STATUS_CHANGE` Event whose `payload.oldi` is the transfer as the message states it, a point or a gate, a time and a level, with the role of the message (a proposal is not an agreement) and the messages it refers to; identity is the message number and never the call sign, the caller states the day through an as-of context, no state is held between messages, no aircraft Entity and no PlanObject is made, and the ICAO format of earlier editions is refused |
| [`aidc`](adapters/aidc.py) 1.0.0 | ingest | AIDC, ATS Interfacility Data Communications (Pan Regional ICD Version 1.0 of ICAO's NAT and APAC groups, pinned by digest and not carried; 64 KiB at most): one message between two ATS units, with the header that holds its number, time stamp and checksum, as its text or its parsed twin → one Event whose `payload.aidc` is the message as stated: the estimate with its block level, crossing condition, Mach number and deviation, the track update, the data link logon or the error report; `PLAN_INJECT` for a current flight plan, `STATUS_CHANGE` for the other twenty, a WARNING for EMG; the fields whose syntax is ICAO Doc 4444's stay text, a wrong checksum or a missing header is refused, no state is held between messages, and no aircraft Entity and no PlanObject is made |
| [`netrid`](adapters/netrid.py) 1.0.0 | ingest | InterUSS remote ID display data: one response of the Remote ID Display Data Observation interface 0.3.0 (pinned by commit and digest and not carried; 16 MiB at most), as its octets or as a parsed object → one `Entity` for each flight with its stated position, height and motion, and one ANNOTATION `PlanObject` for each cluster; a details response → one `Entity` under the flight id and instant the caller gives, with the operator and the aircraft's identifier in the residual only, because they are personal data; recent paths state no instants, so no Track is made; nothing is claimed about ASTM F3411, which was not read |
| [`gmdss_dsc`](adapters/gmdss_dsc.py) 1.0.0 | ingest | Maritime digital selective calling (Recommendation ITU-R M.493-16, with the expansion sequences of M.821-1, both pinned by digest and not carried; 4 KiB at most): one call, as its symbol numbers or its parsed twin → one Event whose `payload.gmdss_dsc` says which call it is, who calls whom, the distress, the position, its time and the channel. A distress alert and its relay are an `ALERT`, every other call a `STATUS_CHANGE`; a test is never an alert, and no severity is above the stated category. The error-check character is verified and a call that fails it is refused, while a damaged expansion sequence is named and carried and never costs the call; a position that is not given is never 0 N 0 E; the instant comes from an as-of context, because a call states none; a symbol without a meaning is carried by its number; the sentence form and the automatic telephone service are refused |
    external format ──▶ Adapter.to_cdm() ──▶ Entity | Event | Track | PlanObject ──▶ platform
    platform        ──▶ Adapter.from_cdm() ─▶ external format          (egress, e.g. TAK)

## Quick start

**Using it.** Nothing but the package, from any directory:

```bash
pip install synapse-cdm

python -m synapse_cdm.harness --adapter pntmap        # replays the fixtures that came with it
python -m synapse_cdm.schemas --out ./schemas         # writes the nine JSON Schemas, anywhere

python -m synapse_cdm.harness --list-adapters         # the names --adapter takes
```

`--fixtures` is optional for an adapter this package ships: omitted, the harness asks the import
system where its own fixtures are and replays those, wherever the package is installed. Pass it
to replay your own set. One exception: for a shipped adapter that overrides
`Adapter.fixture_instance` (`dis7` today) a caller-supplied `--fixtures` is refused with exit `2`,
because the hook supplies the context of the packaged fixtures only. Both commands also install
as `cdm-harness` and `cdm-schemas`.

The harness's six checks are the **Synapse Conformance Suite**'s A–F. Nine more — determinism,
malformed-input refusal, unknown-field preservation, temporal correctness, identity stability,
version compatibility, streaming, parser robustness and resource limits — run beside them:

```bash
python -m synapse_cdm.suite conformance run --adapter cat021        # the fifteen checks
python -m synapse_cdm.suite conformance run --adapter cat021 --format json
python -m synapse_cdm.suite conformance list                        # roster with declared maturity
```

It installs as `synapse`, so `synapse conformance run --adapter cat021` is the same command.
A check that does not apply reports `SKIP` with the declaration that made it inapplicable, never
`PASS`; `--require A,B,C` exits non-zero if any letter it names is `FAIL` **or** `SKIP`. The
fifteen checks, what makes each one applicable, and how `MATURITY ELIGIBLE` is computed from them
are documented at
[docs.synapsecommand.com/cdm/conformance-suite](https://docs.synapsecommand.com/cdm/conformance-suite).

**`--list-adapters` shipped in 1.1.0.** It was on `main` and absent from 1.0.0 for one release,
and this paragraph carried that warning; on an installed 1.0.0 the third command above still fails
with argparse's `unrecognized arguments`, which is worth knowing only if that is the version you
have. From 1.1.0 the roster is a command rather than a table to trust. See MIGRATIONS.md,
"1.1.0".

The wheel deliberately carries no copy of the published schemas — a third copy of a generated
artefact is a third thing that can go stale — so `python -m synapse_cdm.schemas --out <dir>`
produces them on demand instead, and they are identical to the ones the repository publishes.

**Working on it.** From a clone of the repository:

```bash
pip install -e "packages/cdm[test]"                   # the package, its two deps, and pytest
pytest -q                                             # the whole suite
python -m synapse_cdm.schemas --check --out schemas   # fail if the published schemas are stale
python gates/wheel_install.py                         # and that the WHEEL is what was tested
```

`pytest.ini` puts `packages/cdm` on the path, so the suite judges the working tree rather than
whatever wheel happens to be in the environment. That is deliberate and it has a cost — nothing
in the suite exercises the artefact a partner receives — which is what `gates/wheel_install.py`
is for: it builds the distribution, installs it into a clean environment and runs the harness and
half the suite against **that**.

## The four canonical objects

| Object | Means | Key fields |
|---|---|---|
| `Entity` | something that **exists** | `entity_id`, `entity_type`, `affiliation`, `position`, `kinematics`, `valid_from/to`, `confidence`, `attributes` |
| `Event` | something that **happened** | `event_id`, `event_type`, `severity`, `related_entities`, `geometry`, `payload`, `observed_at`, `received_at`, `validity` |
| `Track` | an entity's **position history** | `track_id`, `entity_id`, `samples[]`, `track_quality`, `attributes` |
| `PlanObject` | something we **push out** | `object_id`, `object_type`, `geometry`, `style`, `label`, `expires_at` |

Every one of them also carries, from `CDMBase`:

- `schema_version` — semver, in **every** serialised object (see [MIGRATIONS.md](MIGRATIONS.md));
- `source` — `{system, adapter, adapter_version, synthetic}`: which translator produced this;
- `source_ids[]` — the external identifiers the object is known by, **at least one**;
- `object_kind` — the discriminator, so a mixed stream can be validated without guessing;
- `integrity` — the PQC signature block: **designed, deliberately not implemented**.

One source payload legitimately becomes several objects. A PNTMAP alert is an
`INTERFERENCE_SOURCE` entity *and* a `GNSS_INTERFERENCE` event, so `to_cdm()` returns a list.

## The rules, and where each one is enforced

**1. Adapters never drop data.** A field with no canonical home goes into `Entity.attributes`
or `Event.payload`, parked under `source_extras` by `lossless.residual()`. Enforced: the
harness compares every scalar in the source payload against the CDM output and **fails** the
adapter on a value that appears nowhere. Values that legitimately change (a unit conversion, a
re-rendered timestamp) are declared in the adapter's `TRANSFORMS` with a reason, and the
harness **prints every declaration on every run** — an exemption is a visible line in the
report, not a silent skip.

**2. Adapters are pure translation.** No filtering, no enrichment, no thresholds. Each of
those is a decision, and a decision made inside a translator is invisible to the audit trail
and unattributable. The reference adapter demonstrates the rule where it is most tempting: a
GNSS jamming emitter gets `affiliation: UNKNOWN` unless the payload states an attribution.

**3. An unknown position is `null`, never `(0, 0)`.** Structural, not conventional:
`Position` requires `lat` and `lon`, so "unknown" cannot be spelled as zeros — it is spelled
by the absence of a `Position`. Note the mirror-image defect: `0.0` **is** a real coordinate,
so `if not lat` is as wrong as null-to-zero. Both directions have a fixture and a test.

**4. An unknown scalar is `None`, never `0`.** 0 kt is measured stillness, 0° is due north,
confidence 0 is certainty-that-*not*. A source's "value not available" sentinel (AIS sends
102.3 for unknown speed) is translated, never passed through.

**5. Every object states whether it is exercise data.** `source.synthetic` is required and has
**no default** — mislabelling exercise data as live can reach an operational picture, and
mislabelling live data as exercise hides it from an operator. Neither direction is safe to
guess, so the format makes someone state it.

**6. Identity is derived, never drawn.** `entity_id` is `uuid5(namespace, system|external_id)`
(`ids.py`), so the tenth report about one emitter updates one entity instead of creating a
tenth. It also makes golden-output tests possible at all. An adapter with no stable upstream
identifier must record what it keyed on (`attributes.entity_id_basis`).

**7. Time has one serialised form.** RFC 3339 UTC, exactly three decimals, always `Z` — the
same pattern the Track contract pins, because two timestamps meaning the same instant must
compare equal as *strings* in golden diffs and chain hashes. `received_at` comes from an
injected clock; adapter code never calls `datetime.now()`.

## Writing the next adapter

Read `adapters/pntmap.py` first — every rule above appears in it at least once. Then read
`adapters/ais.py` if your format is binary, packs several fields into one wire value, or spells
"unknown" as an in-band number — it has ten such sentinels, one of which (draught 0.0) is also
a plausible reading, and it is the one adapter whose egress format has nowhere to park a field
it cannot map. Or read `adapters/tak.py`, which is where the awkward cases live: XML rather than JSON, a bidirectional
`from_cdm()`, a source sentinel that must become null, an enum collapse that has to stay
recoverable, and the two fixture forms an XML adapter needs in order to be checked at all.

Read `adapters/adsb.py` for the case where the format does not give you the value at all. Three
of its problems recur in any surveillance feed: a **frame with no timestamp**, so `observed_at`
is receipt time and has to say so; a **position that needs a second message** to resolve, which
is where the line between translation and fusion gets drawn and where a reference position
supplied as *configuration* is legitimate while a cache is not; and **two fields that look like
one** — a barometric and a GNSS altitude, which must not be collapsed into `alt_m` however
convenient it would be. It is also the adapter whose gate earned its keep most visibly: the
byte-exact round trip found two silent data losses that every other check passed.

Then:

**1. Declare the class.** The contract is checked at class-definition time, so a mistake here
fails at import rather than at 03:00 on the first outbound push.

```python
class TakAdapter(Adapter):
    name = "tak"                     # unique; how the harness and every SourceRef name you
    version = "0.1.0"                # semver; goes into source.adapter_version
    direction = "bidirectional"      # then you MUST override from_cdm()
    system = "TAK"

    TRANSFORMS = {"event.@time": "re-rendered into the CDM's fixed-millisecond form"}

    def to_cdm(self, raw: bytes | dict) -> list[CDMBase]:
        ...
```

**2. Map the fields.** [FORMAT_COVERAGE.md](FORMAT_COVERAGE.md) already holds the CoT and
STANAG 4676 mappings, row by row, with the six known gaps named — that table is your
specification, and a test resolves every path in it against the models so it cannot go stale.

**3. Park everything else.** List the dotted paths you consumed, hand them to
`lossless.residual(raw, consumed)`, and put the result in `attributes["source_extras"]` /
`payload["source_extras"]`. Do not enumerate leftovers by hand: the block a source adds in its
next firmware release is exactly the one nobody remembers.

**4. Refuse what you cannot read.** A missing required field or an unmappable severity raises.
Do not default it — an alert that arrives labelled `INFO` because its severity was unreadable
is worse than one that fails loudly. An enum that *has* an `UNKNOWN` member is different: use
it, and keep the source's own word in `attributes`.

**5. Ship fixtures.** At least three synthetic payloads in this package's `fixtures/<name>/`,
including one that exercises the awkward path (a missing position, an unknown type, a vendor
block you have never seen). No real data, ever. If your adapter lives outside this package, put
them wherever you like and pass `--fixtures` — the harness is not fussy about where they are, only
about there being some.

**6. Record the golden output and read it.**

```bash
python -m synapse_cdm.harness --adapter tak --update-golden
```

Then **review the diff before committing it** — `--update-golden` is how a defect becomes the
expectation. Both defects found while building the reference adapter were caught by reading a
golden file, not by a failing test.

**7. Add the tests.** Copy the shape of `tests/test_cdm_pntmap_adapter.py`: one test per claim
in your adapter's docstring. If you are bidirectional, the harness already round-trips you —
declare `direction = "bidirectional"`, override `from_cdm()`, and the `roundtrip` column judges
what comes back. A JSON emitter is compared by values, not bytes (key order changes, omitted
optional fields come back explicit). Anything else is compared under the tolerance the class
declares in `ROUNDTRIP_TOLERANCE`, printed with every report: `bytes`, the default, is octet
equality against the byte fixture; `values`, for XML, re-ingests what was emitted and requires no
source value missing from the parsed twin, with `ROUNDTRIP_TRANSFORMS` naming what egress
legitimately re-stamps. Your own round-trip test in `tests/` is your statement of the claim; the
column is the suite's.

## The harness

```
python -m synapse_cdm.harness --adapter <name|module:Class> [--fixtures <dir>] [--json]
                              [--schemas <dir>] [--now <RFC3339>] [--update-golden]
                              [--synthetic true|false]
python -m synapse_cdm.harness --list-adapters [--json]
```

`--list-adapters` prints the registry and exits `0`: name, version, direction, **fixture
directory** and system. The fixture column is there because `stanag4676` replays `fixtures/nits`
and that relation was folklore until `Adapter.fixture_dir` made it a declaration — folklore that
produced a nine-adapter sweep reporting nine greens with one of them vacuous. Before this flag the
roster was reachable only by getting something wrong: `--adapter typo` returns it inside a
`LookupError`, and a bare invocation returns argparse's usage line, which names `--adapter` and
not one value it takes. **It shipped in 1.1.0**; on 1.0.0 — the one release without it —
the roster needed a clone or an editable install.

Six checks per fixture, and an unrun check reports `SKIP` — never `PASS`:

| Check | Fails when |
|---|---|
| `translate` | `to_cdm()` raised. One bad fixture never stops the run; the rest are still judged. |
| `schema` | an object violates the **published** JSON Schema in `/schemas` (not the model — the schema is what other languages read). |
| `provenance` | `source.*` incomplete, `synthetic` unstated, `source_ids` empty, an event missing a timestamp. |
| `lossless` | a source value appears nowhere in the output and is not a declared transform. |
| `roundtrip` | for an `egress`/`bidirectional` adapter: a value present in the source payload is absent from what `from_cdm()` emits. `SKIP` for ingest-only adapters. |
| `golden` | the output differs from the recorded expectation, reported path by path. |

Nothing in the harness knows anything about any particular adapter — it resolves
`module:ClassName` as readily as a registered name, which is what makes it usable as the gate
for adapters the AI adapter factory generates and this repository has never seen.

**Exit codes: `0` every fixture passed, `1` fixtures ran and some failed, `2` the run could not
happen — no fixture matched, the `--schemas` directory held no schemas, `--fixtures` was
omitted for an adapter this package does not ship, `--fixtures` was given for a shipped adapter
that overrides `fixture_instance`, or that hook refused the invocation (`dis7` under
`--synthetic false`).** The third one exists because `2` and `1` send a reader to different places — `1` says
debug the adapter, `2` says fix the path you passed — and because a run that matched nothing used
to exit `0` with `0 passed, 0 failed`. It does not any more: an absent directory, an empty one and
one whose only content is a `spec/` subdirectory are the same failure, and the message names the
adapter, the directory searched and the rule that selected nothing. `--json` prints nothing at all
in that case, because the shape of a report is itself a claim that fixtures were judged.

**The fixture directory is not always the adapter's name, and you no longer have to know that.**
`stanag4676` reads its fixtures from `fixtures/nits` — the adapter is named for a covering
document and the directory for the bytes it holds — and pointing `--fixtures` at
`fixtures/stanag4676` is the invocation that used to pass vacuously, because that directory held
only pinned standards (it has since been removed; the pins are in `fixtures/nits/spec/`). Each adapter now DECLARES its directory (`Adapter.fixture_dir`) and the
harness resolves it through `importlib.resources`, so omitting `--fixtures` is always right for a
shipped adapter. `tests/test_cdm_harness.py` holds the same map written out by hand and requires
the two to agree, so a new adapter cannot join the roster without one.

**`--fixtures` is required for `module:ClassName`**, and refused rather than guessed at. This
package ships fixtures for the adapters IT ships; guessing at `fixtures/<your name>` would either
miss — a failure naming a directory you never mentioned — or HIT, because your adapter's name
collided with one of ours, and then your code is judged against our payloads and every check
passes or fails for reasons that have nothing to do with it.

### Four things the harness cannot check for you

Adapter #11 mutation-checked its own assertions and each mutation found a hole that a green run
had been hiding. They generalise, so they are here rather than in one adapter's notes. The last
arrived later and by a different route — from verifying a published release rather than from
mutating an adapter — and it is a property of the DISTRIBUTION rather than of any adapter.

**A fixture whose behaviour is invariant under the harness clock exercises nothing.** The harness
injects ONE frozen instant for a whole fixture directory. CAT048's two midnight-rollover fixtures
describe times of day that resolve to the receipt date at that instant — so they produced correct
golden files, passed every check, and tested no rollover in either direction. A fixture that
depends on the *relationship* between the payload's time and the clock has to inject its own clock
from `tests/`, and the fixture row should say so; the harness pass is about the golden file, not
about the behaviour. This will recur for every format that states a time of day without a date,
which is most of them.

**A round trip proves self-consistency, never correctness. Correctness needs an external anchor.**
`encode(decode(x)) == x` and `inverse(direct(x)) == x` both pass when the two halves share a wrong
constant, because the error cancels. Replacing WGS-84's semi-major axis with its semi-minor — a
21 km error — passed every one of CAT048's geodesic inversion tests for exactly that reason. The
hole class is **any derive/invert pair whose shared constants encode a MODEL rather than a single
documented scale factor**: an LSB is one number a reviewer checks against the specification by
eye, an ellipsoid or a projection is not, and only the second kind can hide inside a round trip.
So audit the model separately, against something outside the implementation —

- `cat048_codec` pins WGS-84 by its published constants and by three geodesic distances computed
  independently of it (one degree of longitude at the equator, one of latitude, the quarter
  meridian).
- `gmtif_codec` already had the right shape and it is worth naming as the pattern: its strongest
  tests are the worked examples the standard itself prints — `BA16 0101100100011100` = 125.31006°
  and −34.876099° = `SA16 1100111001100110` — which are anchors the implementation cannot
  influence.
- `asterix_cat021`'s scale factors are the safe kind: each is a single stated LSB, checkable
  against the document without running anything.

**A wheel-only consumer CAN run the round-trip proof for every emitter, since 2026-09-16.** Until
then `roundtrip` reported `SKIP` when `from_cdm()` returned bytes it could not compare
structurally, and the SKIP text read "the adapter must ship its own round-trip test in `tests/`" —
an instruction that was correct and unreachable from a wheel, because `tests/` is not packaged, so
a consumer who installed from PyPI read a pointer to a directory they did not have. The floor a
wheel-only consumer got was **ingress** conformance, and egress byte-exactness was proved only in a
clone. Every adapter that declares an egress direction was affected — twenty-two of the fifty-one
shipped adapters, every one of which now declares its tolerance: the eleven that existed on
2026-09-16 each emitted something the check could not parse as JSON, and the eleven that shipped since
(`geojson`, `c2sim`, `dis7`, `link16_gateway`, `cat010`, `cat020`, `cat019`, `cat063`, `cat065`, `cat001` and `cat002`) declared theirs from the start. The second
of the two repairs that paragraph named was taken: the harness compares the emitted bytes itself,
under the tolerance each class declares in `ROUNDTRIP_TOLERANCE` — octet for octet for the seventeen
binary and line-oriented codecs, and by re-ingest (`values`) for the XML emitters, whose format
cannot promise octet order, and for the one JSON emitter the harness compares by value anyway —
and prints the declaration with every report. The tests in `tests/` still
make the same claims; they are each adapter's own statement of it, and the column is the suite's.
The person who needs to know is the one reading `20 passed, 0 failed` from an installed copy, and
what that line covers now includes the way back.

**The roster sweep is a manual protocol act, and prose counts are what it is for.** When an
adapter joins the shipped roster, every document that restates how many adapters there are has to
move with it, and the ones that also do the pair arithmetic have to move twice — and nothing in
the harness reads prose. This paragraph states no total, on the same reasoning as the last of the
rules below: a restated count re-drifts and a citation cannot. The allowlist named at the end of
this section is the enumeration, and it is a floor rather than a census, because an allowlist
cannot find a site nobody has added to it. The sweep is:

1. **`grep` every spelled-out number within 120 characters of the word "adapter"**, across
   `*.md`, `*.mdx` and `*.py`. The narrower form — grepping for the *previous* count word, "eight"
   or "nine" — is what the adapter #11 sweep started with, and it missed
   `synapse_cdm/__init__.py`, which still said "five adapters means ten translations" four
   adapters later. A site that is stale by more than one release does not contain the previous
   count word, so searching for it cannot find the sites that have drifted furthest.

   **A SYNTHETIC TEST FIXTURE THAT SPELLS A COUNT IS A LIVE SITE, and this rule's own file set
   is why.** The set is `*.md`, `*.mdx` and `*.py`, so a fixture inside a `.py` module is swept
   exactly like prose — and a fixture is written to *look* like the thing it stands for, which
   is precisely what makes it indistinguishable from a real claim to a grep. Commit `90f65f7`
   reworded two such fixtures in `gates/bump_derivation.py` and its test module, where
   before-and-after strings had been given a roster count to differ by; they now differ by a
   neutral phrase and state no count at all. **The repair is to make the fixture stop stating
   the fact**, not to exempt the file: an exemption would have to be renewed by judgement every
   round, and rule 7 already prefers deleting a restated count to maintaining one. This is the
   same shape as the quoting trap `tests/test_cdm_publication.py` records for the deploy
   markers — a checker that spells the forbidden string carries it — one layer over: there a
   correction became a carrier by quoting, here a fixture becomes one by illustrating.
   **Found by the manual reverse sweep**, as the one commit of nine that no tracked `.md`
   accounted for, which is what that sweep is for.
2. **Check the pair arithmetic at every site that states a number**, not just the count. Two
   documents disagreed on whether it is `N×(N−1)` or `N(N−1)/2`, which for the nine adapters of
   the day was 72 against 36; neither was wrong on its own page and together they were a
   contradiction. At today's fifty-one adapters it is 2550 against 1275.
3. **Read every sentence that states the count TWICE.** `symbology.py` and
   `docs/docs/cdm/entity.mdx` both carry "so that fifty-one adapters cannot grow fifty-one
   slightly different opinions", and commit 94c000a had to repair that sentence half-updated —
   "seven adapters cannot grow six" — which reads as prose either way.
4. **Read the gap list's own tallies.** `FORMAT_COVERAGE.md` gap 1 counts how many adapters park
   a private name key, and it had been undercounting itself by one adapter since adapter #6. A
   count that IS the argument decays exactly like any other.
5. **Count the SUBSETS too, and not only the roster.** A count that names a subset — "the
   `ICAO24` namespace serves N adapters", "the contract has been stable across all N of them" —
   looks safe because it is not the roster count, and drifts for the same reason with nothing
   watching. The SDK close-out sweep found both of those wrong: `version.py` argued the
   1.0.0-not-0.x ruling from "ten adapters are shipped … stable across all NINE of them", one
   sentence stating the count twice and half-updated; and `stanag4676.py` said three adapters
   share the `ICAO24` source-id namespace when `cat048` had made it four. The second is the
   harder shape, because the subset is derivable from the code and the prose was the only place
   it was ever counted.
6. **Know which counts are NOT drift, so the sweep does not churn them.** Two kinds are correct
   while disagreeing with today's roster, and both have to stay: a **past-tense narrative** about
   a specific past run (`harness.py` and `adapter.py` both describe "a gate sweep over all nine
   adapters", which is a thing that happened, not a claim about now — the past tense is what
   marks it, and where it would not, this repository writes "of the day"), and a **changelog
   entry**, where "now serves three adapters" means at that release and updating it would falsify
   the record. `tests/test_cdm_prose_counts.py` exempts the `MIGRATIONS.md` occurrence by path
   and then requires it to still be inside `## History` and still to be *behind* today's number,
   so the exemption cannot quietly come to cover a live claim.
7. **Prefer deleting a restated count to re-syncing it.** Two sites this round said what gap 1's
   table already said and both were stale — `ais.py` at "four keys across two adapters" and the
   NITS section at "four private keys… no seventh key" while the table read eight and seven.
   Neither was re-synced; both now cite gap 1 and state no number, because a second statement
   re-drifts and a citation cannot.
8. **PIN THE DERIVATION, not just the number — and this rule exists because a count was
   mis-derived twice, identically, by two rounds that had each just diagnosed the same class of
   defect.** The number in question is how many times one phrase occurs across this repository —
   the phrase written `1\.1\.0 candidate` throughout this rule, **as the regex rather than as
   itself, because a paragraph that spelled it out would change the count it describes** — which
   two consecutive commits asserted as an untouchable at **35** while the derivation each round
   actually typed was a `grep` over a hand-written list
   of extensions — `*.md`, `*.py`, `*.json` — which **excludes `docs/docs/changelog.mdx` and yields
   34**. The assertion was right and the derivation behind it was wrong, which is the worst
   arrangement of the two: nothing failed, and the next round inherited a method that disagrees
   with the answer it produces.

   **The repair is that the file set is `git ls-files` and there is no extension list anywhere.**
   Stated once, as one command a human can run:

   ```bash
   git ls-files -z | xargs -0 grep -Ioh '1\.1\.0 candidate' | wc -l    # 35
   ```

   and implemented once, in `tests/test_cdm_prose_counts.py`'s
   `occurrences_over_tracked_files()`, which **the guard itself calls** — so the check and the
   checker cannot disagree, because there is only one of them. Any extension a future round adds
   to the tree is inside the derivation the moment `git` tracks it, which is the property a
   remembered list of suffixes cannot have. The general rule: **a count whose derivation is a
   command somebody retypes each round is a count that will be re-derived differently.**
9. **A RECORD THAT DISCUSSES A TOKEN BECOMES A SITE OF IT, and a note that corrects a figure
   becomes a carrier of the figure.** This is one class with several instances on record, and it
   was met and ruled on separately at every one of them before it was named here. The two halves
   are the same defect: a document that spells a string in order to forbid, correct or announce it
   is thereafter a site that spells that string, and a note that restates a figure in order to
   supersede it is thereafter a place that figure is stated. What makes it expensive rather than
   untidy is that a carrier always sits upstream of a checker — the sweep that later looks for the
   string finds the correction and calls it a defect, and the guard that asserts a live figure
   passes on the correction's copy of it. **A carrier does not fail; it stops something else from
   being able to fail**, which is why every instance below was found by mutating a guard or by a
   hand sweep and none of them by a red build.

   The instances, each left at its own record rather than re-derived here:

   * **The phrase rule 8 pins.** Rule 8 refers to it as a regex and never as itself, because a
     paragraph spelling it out would move the count it describes, and
     `tests/test_cdm_prose_counts.py::test_this_module_does_not_spell_the_phrase_it_counts`
     asserts the counting module's own source carries no literal occurrence — so the trap is
     closed rather than avoided by care. Met a second time as prose, where an audit paragraph in
     `FORMAT_COVERAGE.md` corrected a claim about that phrase by quoting it; `MIGRATIONS.md`
     records the closure, and records that it had not yet sprung, which is the only time closing
     one is cheap.
   * **The strings that mark the deploy mechanism.**
     `tests/test_cdm_publication.py::test_the_record_does_not_restate_the_deploy_mechanism` states
     the pattern in one sentence — a checker that spells the forbidden string is itself a carrier
     of it — and IMPORTS the markers rather than restating them, after quoting both in order to
     forbid them made the deploy gate's own sweep find the checker.
   * **The paragraph announcing a guard, which dug that guard's hole.** `MIGRATIONS.md` records
     it: the announcement quoted the defective sentence it was reporting, that sentence carried
     the phrase the guard searches for, and the guard would therefore have stayed green with the
     sentence it exists to require deleted.
   * **A correction note re-quoting the figures it corrected.** The KLV 2 arithmetic repair in
     `FORMAT_COVERAGE.md`, whose first draft described the repair by restating the superseded
     figures — so dropping a live figure from the entry still passed on the note's copy of it.
     Found by the mutation check on the repaired guard, inside the commit that wrote both.
   * **A round's own record carrying a REFUTATION that was later withdrawn, and this is the
     direction the rule was missing.** The four instances above are all carriers of a token or a
     figure. This one carried a *negative claim* — a round recorded that an untouchable named a
     figure its derivation does not report, the next round traced the figure and found it sourced,
     gated and correct at birth, and the refutation was withdrawn at its own site in
     `MIGRATIONS.md`. The withdrawal did not reach the round's node in `klv_pin.json`, which went
     on asserting it unqualified until a sweep went looking. **A carrier of a refutation is worse
     than a carrier of a figure, and the asymmetry is the point**: a figure has a derivation
     somebody may re-run out of habit, while a refutation reads as the work already having been
     done, so it is believed instead of checked. This one was believed — it left the record as a
     later brief's premise and arrived back as an instruction to strip a live gated figure. **What
     it costs is a whole round**, which is more than any of the four above cost.

     Two things follow for the treatment. **A withdrawal is a sweep and not an edit**: withdrawing
     a refutation means enumerating every site that carried or quoted it, which is why the check
     that found this one walked the records and the pins as DATA rather than reading prose. And
     **where the site is an append-only history, the withdrawal is a dated clause placed where a
     sweep lands** — adjacent to the field that carries the claim, with the withdrawal in the key's
     own name — rather than an edit to the field or a clause at the end of the node. The first
     placement of this one was at the end of the node, which a reader reaches and a `grep` does
     not.

   **The rule already in force at every one of them, stated once here because it was that many
   local rules before**, and the fifth was found by a sweep run under it rather than met head-on. Describe, do not quote — a correction names what was wrong and does not
   reproduce it. Every path by basename, this document included, and no self-reference anywhere,
   because a phrase that recurs for unrelated reasons is not evidence that a path was named. And
   each live figure exactly once, with its basis.

   **WHAT IS MECHANIZED.** Three of the five are guarded, and all three the same way — by making
   the token unspellable at the site rather than by detecting a spelling: the phrase is assembled
   from parts, the markers are imported, the path is required by basename. That works wherever the
   token is **enumerable in advance**, and it is the first thing to try. **The two that are not
   guarded are the two whose carried thing is not a token**: a figure and a refutation. Neither is
   enumerable in advance, and the second is not even a string — a refutation is a claim, and the
   same claim has as many spellings as a round has sentences.

   A figure is not enumerable in advance, so the fourth needed a different answer, and **the
   briefed form of it — a check that refuses re-quotation inside correction notes — was specced,
   measured and refused.** Two formulations were tested against the tracked record rather than
   argued about, on the treatment the four refuted reverse-sweep formulations got:

   * *a repair-marked paragraph states no digits* — **refuted.** Of the repair-marked paragraphs
     in the three long records at the time of writing, all but ten carried digits, and nearly all
     of those digits were dates, section numbers, or the corrected live figure itself. The rule
     would refuse the correct form of a correction note far more often than the defective one.
   * *a number occurring only inside a repair-marked paragraph is a superseded figure* —
     **refuted**, and more instructively. It produced candidates across those same records and
     every one inspected was a tag number, a reference number or an HTTP status code. It cannot do
     better in principle: where the discipline holds, a superseded figure is **absent by
     construction**, so the rule's true positives are exactly the cases that no longer exist.

   **The deciding argument is stronger than either measurement.** What KLV 2's note superseded was
   not a token but a figure PAIRED WITH THE WRONG BASIS — both of its numbers are live today and
   both are stated in the repaired entry. Recognising a figure attached to the wrong basis
   requires knowing which basis is right, and that is a reading of the prose and not a derivation
   from the tree. **Recorded as refused**, so the next round attempting it starts from what has
   been ruled out rather than from the idea.

   **WHAT WAS MECHANIZED INSTEAD is the direction the tree settles, which is the move rule 8 made
   one class over: check the consequence, not the intent.** A carrier's consequence is that a
   guard loses the ability to fail, and that is countable without reading anything. KLV 2's live
   figures are now asserted to occur **exactly once** in the section rather than merely to be
   present, so a second copy anywhere in it fails the build with nothing having had to recognise a
   correction note. The figure WITH ITS BASIS is what is counted and never the bare numeral —
   each of those numerals is a live tag number or reference number elsewhere in the same section,
   so a bare count would be counting other claims.
   `test_the_klv_2_figure_guard_is_not_vacuous_in_either_direction` mutates the real section in
   both directions — figure dropped, figure re-quoted — to prove the guard can fail in each.

10. **AN INDEX OF WHAT IS CHECKABLE IS ITSELF A CLAIM, AND IT GETS SWEPT LIKE ONE.** A record
   this size stops being read row by row and starts being read through its own summaries: a table
   that says which of its claims are gated, a cell that says a figure is derived rather than
   written down, a treatment column naming the test behind a row. Those summaries are the fastest
   thing in a document to trust and the slowest to check, because checking one means reading the
   thing it summarises — which is the work the summary exists to save. **A false one does not merely
   mislead, it redirects the sweeps**, and that is the whole cost: an ordinary stale claim waits to
   be found, while a false index sends the next reader somewhere else and keeps on sending them.

   Three instances, all in `PUBLICATION.md`'s "gated and witnessed" table and all found by sweeping
   the table's own cells rather than the claims underneath them:

   * **A cell said a figure lived in no prose, and the entry above it spelled that figure three
     times in the same file.** It was false in the commit that wrote it. The count it waved off is
     the one that then decayed, through two rounds whose stale-count sweeps each read the cell,
     believed it and looked elsewhere — so the record's own excuse for the miss was the cause of
     it. `MIGRATIONS.md` records the repair.
   * **A treatment cell named a gate and misdescribed what that gate enforces.** It said
     `tests/test_cdm_release.py` forbids an `Unreleased` section once a release tag exists. That
     gate's rule is conditional on the moved set: the section is *required* while shipped files
     have moved past the tag, and forbidden only when the tree is identical to the tag. The
     sentence was consistent with the tree in the hour it was written, when nothing had moved and
     no such section existed, and was refuted about an hour later when the section came back under
     the tag — where it has stood since, above the table, in the file the cell is about.
   * **One label carried two disjoint senses and the table defined only one of them.** Its terms
     table explained a gated claim as one that cannot go stale because a test fails, while rows
     further down applied that same label to claims whose truth lives at Cloudflare, which the
     suite cannot reach and must not want to; what refuses those is `gates/deploy_record.py`, and
     running it is an act a person performs. Both senses are real and the table needs both. What
     proves they are not one sense is two rows of the same table: an alias claim that went false
     *inside the round that wrote it*, and another superseded a day later, each caught by somebody
     running the gate and neither by a build going red.

     **REPAIRED IN TWO ROUNDS, AND THE SECOND HALF IS THE INSTRUCTIVE ONE.** The finding round
     named the two senses in a paragraph and left every row under the collapsed word, reasoning
     that relabelling them would discard the weaker sense. It is the other way round: applying the
     weaker label to the four rows that earn it is what keeps that sense, and two terms are only
     worth defining if the rows use them. So the terms table now carries a row for each, and every
     row of the sweep table carries one of them — four protocol-gated, three suite-gated of which
     one at one remove, and none under the retired word. **A note that a label is wrong is not a
     label that is right**, and for the whole interval between the two rounds this bullet was the
     note. The tier vocabulary turned out to be gated by
     `tests/test_cdm_publication.py::test_the_record_states_what_it_cannot_check`, which went red
     on the rename; mutating it then showed its roster check was satisfied by the paragraph that
     DISCUSSES a tier while the tier row itself had been renamed away, so it reads the table row
     now. That is this rule's own defect found inside the check meant to enforce it.

   **The failure shapes differ, and the second is the one to watch.** The first was simply false.
   The third was one word doing two jobs — the defect the record had just adjudicated one class
   over, for "signed". The second is subtler: a claim true of a moment, stated as a property of a
   mechanism. That is rule 8's substitution moved onto a gate's contract, a reading off the tree
   standing in for the derivation that produces it, and re-reading the cell cannot find it — the
   cell was accurate when written and describes the wrong thing.

   **What follows for the sweep is one line: the summary cells are in scope, and they are cheaper
   to check than what they summarise.** A cell naming its own tier, or saying `derived by the gate`,
   `stated in no prose` or `already dated`, is an assertion about this repository, and the named
   test either
   exists and asserts that thing or it does not. **Nothing here is mechanized, and the reason is
   worth stating**: checking that a cell names a test that exists is nearly free and nearly
   worthless, while checking that the test asserts what the cell says it asserts is a reading of
   two files. So this is a protocol act like the roster sweep, and what bounds its cost is that a
   table is finite.

11. **THE PARKS TABLE IS A STANDING SWEEP SURFACE, AND ITS SET-CLAIMS ARE DERIVED RATHER THAN
   READ.** `FORMAT_COVERAGE.md`'s parks table is the fastest-decaying surface in this record,
   because its rows cite the tree's most-moved parts — the held documents, the shipped adapters,
   and each other. Three instances put it on this list, each verified at its own site rather than
   from a summary:

   * **A row denied its own artefact for a day.** `adapters/imapb_codec.py` landed in `431b0c5`
     and park 5's row went on calling the artefact blocked while the plan table's park 5 column had
     already recorded the landing — the row and the plan cell disagreeing about one fact. `MIGRATIONS.md` records the disjunction
     sweep that found it.
   * **Four of the nine open rows had decayed in one pass** — parks 2, 3 and 6 and park 11's plan
     cell — each repaired with its reason stated in the row it repairs, by the decay sweep of
     2026-08-28.
   * **Park 12's partition outlived the closure of two of its own members.** Flagged once for an
     unrelated ambiguity, then re-derived and found stale on a test that does not need the
     ambiguity resolved. `MIGRATIONS.md` records the finding and the round that repaired it.

   **THE THIRD IS A DIFFERENT SHAPE FROM THE FIRST TWO AND IT IS WHY THIS IS A RULE.** The first
   two are claims that went stale about their own row's subject, and re-reading the row finds them.
   The third is a claim about a SET, and **nothing in the sentence changes when one of its members
   closes** — so re-reading that row as carefully as you like cannot find it, because the row is
   not where the change happened. That is rule 10's disease one class over: not a summary that
   misdirects a reader, but a claim whose truth lives in rows nobody re-reads together.

   **THE SWEEP'S SUBJECT IS THE TABLE, CLOSED ROWS INCLUDED, and the scope is written down
   because without it the list below reads as open-scoped off its first bullet.** The witness is
   the fourth instance recorded further down and it is cited rather than restated: the gate found
   it in a **closed** row, in a clause about a park that closed after the clause was written.
   **Closure freezes a park, not the sentences its row spends on other parks** — a row stops
   waiting on anything and goes on asserting things about rows that have not — so a row's own state
   is no evidence at all about whether its claims have decayed. One bullet below is open-scoped,
   and by its subject rather than by choice: an unheld document, an unwritten ruling and an unbuilt
   artefact are what an OPEN row waits on, and a closed row waits on nothing.

   **The sweep, per round:**

   * **each open row's blocker re-checked for EXISTENCE** — is the document still unheld, is the
     ruling still unwritten, is the artefact still unbuilt. Never inherited from the row and never
     from a brief. This is the one the scope note exempts;
   * **every row's plan cell against what its plan actually needs**, which is the pairing that
     produced two of the three instances above;
   * **every row's partitions and set-claims RE-DERIVED against current membership**, which is the
     one no amount of careful reading substitutes for — and the one the fourth instance came out
     of, which is why this bullet's subject is the table and not the open half of it.

   **WHAT IS MECHANIZED, and the split is stated so a green cannot be mistaken for a clean bill.**
   `gates/parks_table.py` derives the table and takes rule 8's move — pin the derivation, not the
   number — in `pin_paths.decompose()`'s form: derive the parts, compare them to what somebody
   stated. `check_set_claims()` walks every set-claim in the table and complains **CLOSED MEMBER**
   for a named park that has since closed and **PHANTOM MEMBER** for one the table does not have;
   `check_stated()` takes a partition somebody wrote and adds **MISSING** and **OVERLAP**;
   `blocker_existence()` answers, for each open row, whether the MISB series its title names is
   held on disk. `tests/test_cdm_parks_table.py` runs all of it in the suite, because a gate
   somebody remembers to run is the arrangement that let these three happen.

   **It caught a fourth instance on its first live run, in a row nobody was sweeping because it is
   CLOSED**: park 1's row listed park 4 among the parks still owning how an item is found in the
   octets, and park 4 closed **116 minutes** after that row was written — `642280b` at 12:08,
   `77210e1` at 14:04, both 2026-08-26 — where the clause then stood for three days. A sweep
   scoped to open rows would not have opened it.

   **AND ONE FORMULATION WAS SPECCED, MEASURED AND REFUSED**, on the treatment this file gives a
   rule the tree refutes. *A set-claim naming its own row is a defect* — refused: park 12's
   partition names park 12, because a row that prices its own park by saying which parks together
   suffice has its own membership as the claim's subject. The rule would have fired three times on
   the single row it was written to protect. It is reported as an observation and is not a problem.

   **WHAT IS NOT MECHANIZED, named rather than left to a reader's optimism**, because checking it
   means reading a cell against the document it cites, and not a derivation from the tree:
   whether a Reason cell's
   quotation is what the pinned PDF says, whether a plan cell describes what its plan needs, and
   whether a row's argument still follows from what it cites. The gate prints these on every run as
   the surface its exit code does **not** cover. That is rule 10's own reasoning applied to this
   rule's own gate: a check that is nearly free and nearly worthless must not be allowed to read as
   the expensive one.

12. **AN EXTERNAL-STATE READING IS DATED AT THE POINT OF READING, AND AN UNDATED TRUE ONE IS
   INDISTINGUISHABLE FROM A STALE ONE.** Everything the tree can derive — a count, a digest, a
   classification — the next reader can re-derive. An external-state reading cannot be re-derived
   from anything in here: a workflow run's status, a deployment's state, a DNS answer, what a host
   serves, whether a park's blocker still refuses. Those facts live outside this repository, the
   suite cannot reach them and must not want to, so what a later reader holds is the sentence and
   nothing else. **The rule is that the sentence carries the instant it was taken.** It binds any
   such reading carried across a session boundary or restated later, and the defect sits at the
   restating site rather than at the reading's.

   **The witness is `PUBLICATION.md` ledger entry 12, cited rather than restated.** A brief called
   a previous round's `waiting` readings stale; read against the run's own status rows they were
   not — the approval registered barely two minutes after the last of them, and the same session
   re-read, saw the run succeed, and acted on it. What made them misleading was a three-day carry
   that dropped their timestamps. **So the defect was never in the monitor, and a better monitor
   cannot fix it**: a reading that was true when taken and a reading that was already false are the
   same sentence once the instant is gone. That asymmetry is why this is a rule about writing and
   not about instrumentation — rule 9's lesson, that a claim's basis travels with it, pointed at
   observations instead of at prose.

   **WHAT COUNTS AS DATED, stated so the sweep does not churn every round record.** A round
   record's heading dates the readings inside it, which is the convention already in force and the
   reason most of this record needs nothing. A reading in a table row, a bullet, or a pin field
   carries its own date, because nothing above it does. **A relative date is not a date** —
   "reachable today", "6 days ago" — and is converted where it is found.

   **The sweep this rule owes is over external-state claims stated in the present tense with no
   instant, and it has been run once.** Its findings are recorded in `MIGRATIONS.md` with each
   one's fresh dated reading, at the round that installed this rule, and they are not enumerated
   here: a rule that lists the defects it was written for becomes a second site for every one of
   them, which is rule 9 exactly. What belongs here is the shape they shared. **All of them were
   re-read and all of them held, and holding is the expected result rather than the point** — an
   undated claim that happens to still be true is precisely the one that gets carried, and the
   sharpest find was in the section whose own recorded lesson is an undated present-tense claim
   about the same host.

13. **A COMPLETION NOTICE IS A CLAIM ABOUT A PROCESS, AND IT IS CONFIRMED AGAINST THE PROCESS
   RATHER THAN BELIEVED.** A background notice reported a long-running command finished, exit zero,
   while the run it named was still going; it was refused because the process table was asked and
   the process was still in it. **What earns this a rule rather than a shrug is which way the error
   points.** A notice that lies by saying *not yet* costs a wait. A notice that lies by saying
   *done* hands the round a result to write down — and every figure a round states about a run, the
   suite total and the skip list and the exit code alike, is downstream of believing that the run
   ended. A false completion is therefore upstream of all of them at once.

   **The confirmation must be an INDEPENDENT read, and the independence is the whole of it.** Asking
   the same reporter a second time is not a second reading. What counts is the process table, the
   command's own exit status taken in the foreground, or an artefact only a finished run could have
   left behind.

   **THIS IS PROCEDURE, AND THAT IS AN EXISTENCE CHECK RATHER THAN A PREFERENCE.** Mechanizing it
   was tried first, because the precedent is real and recent: a prose sweep that had been procedure
   became a gate with no skip state once the token it hunted turned out to be enumerable in advance.
   That move does not reach here. The notice is not a string in a tracked file and not a fact about
   the tree — it arrives from outside the repository on a channel no member of the suite can
   observe, and this tree carries no hook configuration for one to be attached to. A gate could
   only check the **consequence**, and one place already does, partially: the reconciliation of a
   release's suite totals across CI, a fresh clone and the maintainer's tree will fail a figure
   taken from a run that had not finished — **but only when some other reading disagrees with it.**
   That is a net with a known hole, not a guard, and it is named here rather than left to a
   reader's optimism, which is rule 10's own instruction about a check that is nearly free and
   nearly worthless.

   **The class has ONE recorded member, and the brief that ordered this rule counted two.** The
   reading it took for the first is the one ledger entry 12 adjudicated the other way, at its own
   site and in as many words: that watcher was not wrong. **A monitor reporting a state that
   changes afterwards is not a monitor that lied** — that is the ordinary condition of every
   observation — and collapsing the two would give back the whole of rule 12's distinction. So the
   ordinal is not carried. One incident, this one; the next to arrive is what would make it a
   pattern.

**A structured-status counter is blind to all of this.** The adapter #11 flip counter walked every
`Status`-bearing table row, correctly reported zero rows left saying `not yet`, and did not see
the two prose sentences in the same section that still described the row set as unimplemented.
Anything that parses tables will report clean while the paragraphs around them contradict them.

`tests/test_cdm_prose_counts.py` now pins the sites in eight documents — the ones the sweep had to
repair, and the ones it found correct and unguarded, which is the state every one of the others
was in before it drifted — so a half-edit at a KNOWN site fails a build. **It also pins one
phrase-occurrence count over the whole tracked tree**, which is rule 8's repair and the only check
in that module whose file set is `git ls-files` rather than an allowlisted path. It is deliberately an
allowlist and not a scanner — a general prose-number check would flag "two altitudes that are two
different measurements" and need an exemption list larger than the sweep it replaced — so
**finding a NEW site is still the sweep's job**, and adding it to that allowlist is how the
sweep's work stops being undone. This file is the one exception, and only inside one fact-class:
every number here that qualifies an adapter, a document or a site is swept file-locally, and each
is either pinned to a derivation or exempt on a ground recorded beside it.

None of them is something the six checks can produce, and that is the point of writing them
down here: a green harness run is a floor.

## DIS 7 Entity State: the `dis7` adapter

One DIS 7 Entity State PDU (144 to 4224 bytes) becomes exactly one `Entity`, and `from_cdm` returns
the original bytes from an unchanged `Entity`. This is an Entity State subset: every other PDU type
and every other protocol version is refused, it carries no IEEE certification, and it claims no
compatibility with any particular simulator.

The adapter takes its context explicitly:

```python
from synapse_cdm.adapters.dis7 import Dis7Adapter, TimeContext

adapter = Dis7Adapter(session="exercise-alpha", synthetic=True, time_context=TimeContext("2026-04-29T06:15:00.000Z", "exercise clock, supplied by the operator"))
entities = adapter.to_cdm(pdu_bytes)
assert adapter.from_cdm(entities) == pdu_bytes
```

`session` and `synthetic` have no default: omitting either is refused with a coded error, and the
state instant and its basis come from the caller, never from the DIS timestamp or a clock.

The same round trip from a shell, with `synapse-dis7`:

```bash
synapse-dis7 decode --input state.dis --at 2026-04-29T06:15:00.000Z --basis "exercise clock" --session exercise-alpha --synthetic > entity.json
synapse-dis7 replay --input entity.json > replayed.dis
synapse-dis7 self-test
synapse-dis7 --version
```

Exit codes: `0` success, `2` usage or context flags, `3` rejected data, `4` file or output I/O.
`decode` and `replay` read the one `--input` file and `self-test` the packaged vectors; the command
writes stdout and writes no file.

The adapter and the command are part of the distribution built from this tree; no release before
3.2.0 carries them, and `synapse-dis7 --version` prints the package version of the build it runs
from. The reference page is https://docs.synapsecommand.com/cdm/dis7.

## TacticalAPI blue-force read side: the `tacticalapi` adapter

One TacticalAPI blue-force response (`rheinmetall.tactical_api.v0`, upstream commit `58661c9`) —
a `GetBlueForcesResponse` snapshot or a `SubscribeBlueForceEventsResponse` stream update, as a
serialized `google.protobuf.Any` or its dict twin — becomes one `Entity` and one `Event` per blue
force, in list order. The adapter is ingest only: it holds no session, reads no network and keeps
nothing between two calls, so a stream is a sequence of calls and gRPC framing stays with the
caller.

```python
from synapse_cdm.adapters.tacticalapi import TacticalapiAdapter
from synapse_cdm.enums import Affiliation

adapter = TacticalapiAdapter(affiliation=Affiliation.FRIENDLY)
objects = adapter.to_cdm(any_bytes)    # Entity, Event, Entity, Event, ...
```

The message carries no affiliation field, so every Entity is `UNKNOWN` unless the caller supplies
one of the four `Affiliation` members, keyword-only, as above; anything else is refused when the
adapter is built, and a supplied affiliation is compared with nothing in the message. A symbol
becomes `Entity.symbol` only when it is a MIL-STD-2525D numeric code, and nothing is converted.

This repository is not affiliated with, endorsed by or reviewed by the interface's publisher; the
name says which published contract the adapter reads. The field table the adapter carries holds
field names, field numbers and enum values derived from the contract's interface definition
files, which the Eclipse Public License 2.0 governs; `NOTICE` states the derivation.

The `tacticalapi` adapter is part of the distribution built from this tree; no release before
3.3.0 carries it. The reference page is https://docs.synapsecommand.com/cdm/tacticalapi.

## SC Link16 Gateway translator: the `link16_gateway` adapter

One report of SC Link16 Gateway 1.0.0 — an internal JSON interface this repository defines, not
JREAP C and not Link 16 — becomes one `Entity` and, when the report carries a position, a
one-sample `Track`. The adapter parses no JREAP C or Link 16 bytes, claims no native
interoperability and transmits nothing; the runtime half of the gateway is the separate
distribution `synapse-link16-bridge`, which this wheel does not carry.

The `link16_gateway` adapter is part of the distribution built from this tree; no release before
3.4.0 carries it. The reference page is https://docs.synapsecommand.com/cdm/link16-gateway.

## Observations: the four payload contracts and the `synapse-decode` host

An environmental measurement or model product — a station reading, a radar sweep, a gridded
field, an imagery product — is an `Event` of type `ENVIRONMENTAL_OBSERVATION` whose
`payload["observation"]` is one of four named contracts in `synapse_cdm.observation_contracts`:
`gridded-field/1`, `point-observation/1`, `radar-sweep/1` and `imagery-product/1`. They are
pydantic models a consumer validates with `model_validate`, or with `contract_of(event)`; a
measured value carries its unit verbatim and the table it was read from, a sentinel is an absence
with its mechanism named, quality flags are carried verbatim, and array values go by reference
unless they fit in `MAX_INLINE_VALUES`. `python -m synapse_cdm.observation_contracts --out DIR`
writes their JSON Schemas, and `--check` says whether a directory is current.

`synapse-decode` is the offline host command the observation adapters share, on the shape of
`synapse-dis7`: it reads one local file with a bound, digests it, checks the digest against
`--sha256` or a manifest row, unwraps a declared gzip stream or one named tar member, and hands
the result to the named adapter with the values the caller supplies:

```bash
synapse-decode list
synapse-decode decode --adapter geojson --input features.json.gz --container gzip --at 2026-09-11T10:00:00Z --basis "dataset publication date" --synthetic > objects.json
synapse-decode decode --adapter readsb_trace --input day.tar --container tar --member 2026/03/14/traces/c1/trace_full_0029c1.json --received-at 2026-03-15T06:00:00Z --synthetic > objects.json
synapse-decode decode --adapter nexrad2 --input ZZZZ20260429_061000_V06.gz --container gzip --received-at 2026-04-29T06:20:00Z --synthetic > objects.json
synapse-decode decode --adapter ndbc_stdmet --input EX001h2025.txt.gz --container gzip --request station=EX001 --station-table stations.json --received-at 2026-04-29T06:20:00Z --synthetic > objects.json
synapse-decode decode --adapter coops_csv --input water_level.csv --request station=0000001 --request product=water_level --request datum=MLLW --request units=metric --request time_zone=gmt --received-at 2026-04-29T06:20:00Z --synthetic > objects.json
synapse-decode decode --adapter airnow_hourly --input HourlyData_2026042810.dat --station-table sites.json --received-at 2026-04-29T06:20:00Z --synthetic > objects.json
synapse-decode decode --adapter grib2 --input fields.grib2.gz --container gzip --received-at 2026-04-29T06:20:00Z --synthetic > objects.json
synapse-decode decode --adapter cog --input dem_tile.tif --request band_file=dem_tile.tif --at 2026-04-28T00:00:00Z --basis "tile publication date" --request time=as_of --received-at 2026-04-29T06:20:00Z --synthetic > objects.json
synapse-decode decode --adapter iem_n0q --input n0q_202604290605.png --at 2026-04-29T06:05:00Z --basis "IEM archive filename slot, UTC, composite nominal time" --received-at 2026-04-29T06:20:00Z --synthetic > objects.json
```

Exit codes: `0` success, `2` usage or context flags (a URL, an `s3://` or a `/vsicurl/` locator is
refused by name), `3` rejected data, `4` file or output I/O. Diagnostics never quote the input, a
request parameter or a manifest URL. A GRIB2 file is cut into its messages, end to end by each
Section 0's total length, and each is handed over with its ordinal, the octet it begins at and,
when it is not the whole file, its own digest. The file, and a gzip's unwrapped octets, are held
to `grib2`'s own bound, 8 MiB (8 388 608 octets), the bound of one message, until a ruling sets one
for files: a larger file is exit `3` before any message is cut. A GeoTIFF's or a VRT's name and
granule, and whether a supplied `--at` is a sensing time or an as-of, are request parameters
(`band_file`, `granule`, `time=sensing_time|as_of`); an IEM N0Q PNG is handed over with the
archive file name's slot as `--at`, refused unless it falls on IEM's five-minute grid (both since
2026-10-17). The contracts and the command are
part of the distribution built from this tree; no release before 3.5.0 carries them. The reference
page is
https://docs.synapsecommand.com/cdm/observation-contracts.

## Layout

Repository root, then the package:

```
packages/cdm/
  pyproject.toml    distribution metadata; version is READ FROM version.py, never restated
  synapse_cdm/
    models.py       the four objects, Position, Kinematics, SourceRef, Integrity, payloads
    enums.py        closed vocabularies; UNKNOWN is a member, never a null
    geo.py          GeoJSON Point/LineString/Polygon and their Multi* forms, [lon, lat], ring closure enforced
    times.py        one timestamp form, one injectable clock
    ids.py          derived stable identity (uuid5) and the id basis
    version.py      the six version constants and the compatibility rule
    symbology.py    MIL-STD-2525D standard identity, CoT affiliation letters
    lossless.py     the never-drop rule as a computable check
    canonical.py    the one serialisation (sort_keys, indent 2, trailing newline), written once
    adapter.py      the Adapter ABC, its class-definition-time gates, the registry
    schemas.py      JSON Schema export (+ --check for CI)
    harness.py      the adapter-agnostic validation harness
    suite.py        Conformance Suite v2 and the `synapse` CLI: checks G–O over the harness's A–F
    conformance.py  the SC-OES conformance tool, dimensions A–E
    manifest.py     the adapter-manifest model
    manifests.py    manifest generation for the shipped roster (+ --check for CI)
    evidence.py     evidence records and badges; the one module allowed hashlib
    oes.py          the SC-OES event block: type ids, ontology identifiers, effective intervals
    oes_registry.py the packaged SC-OES registries, read offline, and their helper surface
    release_notes.py release-note rendering for the release pipeline
    observation_contracts.py  the four observation payload contracts and their helpers
    decode_host.py  `synapse-decode`, the observation adapters' offline host command
    registry/       the three packaged SC-OES registries, read as data
    adapters/       one module per external system (pntmap, tak, ais, adsb, …)
    fixtures/       synthetic payloads + golden outputs
schemas/            published JSON Schema, generated — never hand-edited
tests/test_cdm_*.py
```

`schemas/` sits at the repository root rather than inside the package because it is the
artefact for OTHER languages: a Go or TypeScript consumer clones this repository and reads
those files, and burying the one thing they need under a Python package layout would be a
Python assumption in a deliberately language-neutral contract. The generator writes both
copies from one source — `python -m synapse_cdm.schemas --check --out schemas` is the CI
form and fails on any drift.

`synapse_cdm` depends on nothing but `pydantic` and `jsonschema` — in particular nothing from
the SynapseCommand product repository (`agents/`, `core/`, `platform/`, `synapse-data/`,
`airtasking/`) — which is why it could be lifted out into this repository at all. It also
contains no crypto: the `integrity` field is designed and deliberately unpopulated, because a
signature computed inside a translator is held by nothing that audits it. Both properties are
enforced by AST over the package's own sources in `tests/test_cdm_boundary.py`, not by this
paragraph.
