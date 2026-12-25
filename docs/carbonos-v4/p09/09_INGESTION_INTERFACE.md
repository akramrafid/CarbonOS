# 09. Interface for gateways, version 1

For the person who programs a gateway later. **Today only simulated gateways can use it** ([08](08_DEVICE_REGISTRY.md)).

Code: `inference/esg_rag/meter_entrance.py`. Every answer below has a test in `tests/test_esg_p09_meters.py`, class `Entrance`.

## Message

```http
POST /api/esg/meters/readings
Authorization: Bearer cbn_gw_…
X-Batch: 4711
X-Sent-At: 2027-01-15T04:10:02Z
X-Signature: <128 hex digits, only if the key was made with a public key>

{"readings": [{"point": "MAIN-1", "at": "2027-01-15T10:10:00+06:00", "value": "48211.3", "unit": "kWh"}]}
```

| Part | Rule |
|---|---|
| Organization, facility, origin | From the key. Nothing in the message can name them |
| `X-Batch` | 1 to 64 letters, digits, `.` `_` `:` `-`. Unique for this gateway for ever |
| `X-Sent-At` | Time of sending in UTC. It shows whether the clock is right |
| `at` | Time of the reading, **with** zone. At most 5 minutes ahead, at most 30 days old |
| `value` | Text, so that no digit is lost. At most 18 digits before and 12 after the point |
| `unit` | Exactly the unit of the point. Nothing is converted or guessed |
| Size | At most 1,000 readings and 256 KB |

## Answer

```json
{"batch": "4711", "result": "RECEIVED", "grade": "UNSIGNED", "received": 60, "stored": 58, "repeated": 1, "refused": 1,
 "refusals": [{"n": 12, "code": "NOT_A_NUMBER"}], "received_at": "2027-01-15T04:10:02.412000+00:00"}
```

One bad reading does not stop the others. `n` is its place in the message, counted from 0. Up to 50 refusals are listed; all are counted.

| Code of one reading | Meaning |
|---|---|
| `MALFORMED`, `NOT_A_NUMBER`, `NOT_A_TIME`, `TIME_WITHOUT_ZONE` | Not readable |
| `IN_THE_FUTURE`, `TOO_OLD` | Outside the permitted time |
| `UNKNOWN_POINT`, `POINT_NOT_APPROVED` | No such point behind this gateway, or no approved setting for that time |
| `WRONG_UNIT` | Another unit than the point has |
| `DIFFERENT_VALUE` | Another value is stored for this instant. **The first one stays** |

| Code of the whole message | Status | What the gateway does |
|---|---|---|
| `KEY_REFUSED` | 401 | Stop and tell a person. Unknown, expired and revoked look the same on purpose |
| `DEVICE_NOT_IN_SERVICE` | 403 | Keep the data, ask later |
| `HEADERS_NEEDED`, `MESSAGE_NOT_READABLE`, `NO_PUBLIC_KEY` | 422 | A fault in the gateway's program |
| `MESSAGE_TOO_LARGE`, `TOO_MANY_READINGS` | 413 | Send smaller messages |
| `SIGNATURE_…` | 401, replay 409 | Below |
| `BATCH_CHANGED` | 409 | The number was used for other content. Nothing is stored, an incident follows |
| `TOO_MANY_MESSAGES` | 429 | Wait as long as `Retry-After` says. 240 messages a minute for each key, 1,200 for each organization |
| `TRY_AGAIN` | 503 | Nothing is confirmed. Send the same batch again |

## Delivery

1. The gateway keeps a message until it gets the answer `RECEIVED` or `ALREADY_RECEIVED`.
2. Without an answer it sends **the same batch number with the same bytes** again.
3. The service stores each reading once. `RECEIVED` is said only after storing.

This is "at least once" from the gateway and "stored once" here. "Exactly once" from the meter to the report is **not** promised: a gateway with a full buffer loses readings, and the page shows the gap.

After a long interruption the backlog is sent oldest first, with the present time in `X-Sent-At`.

## Signature

Optional for each key. With a public key (Ed25519), only signed messages are accepted. What is signed, and a fixed example, stand in `inference/esg_rag/meter_signature.py` and [06](06_R00_OLD_FAULTS_CORRECTED.md). A signature shows who sent the bytes. It does not show that the meter measures correctly or exists.

## Protocols

| Way | State |
|---|---|
| HTTPS, messages as above | Built, and tested with simulated gateways on one computer **over an open line only**. **Corrected on 25 December 2026 (P09-R01):** the first text said "built and tested". The encrypted way was tested later, on one computer with invented certificates ([P09-R01, 08](../p09-r01/08_ENCRYPTED_TRANSPORT.md)) |
| MQTT, OPC UA, LoRaWAN, WebSocket | **Not supported.** No code. A bridge would send to this entrance |
| Modbus | Only between meter and gateway inside a factory, reading functions only. Nothing in CarbonOS speaks it |
| Blynk | **No connection**, on purpose |

The entrance has no answer that carries a command. There is no way to a machine.

## In service

The entrance runs as a second process of the same program (`readings` in `docker-compose.yml`, profile `meters`, not started by default). A proxy sends `POST /api/esg/meters/readings` there and everything else to the first process. The reason is measured in [16](16_PERFORMANCE.md). Encryption on the way is the task of that proxy and has **not** been tested, because connections from outside are closed (gate G00-B).
