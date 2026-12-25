# 08. The encrypted way

**Verified: TLS between an example gateway and the service, on one computer, with invented certificates.** Not verified: a server, a public certificate, a proxy, a real gateway, the internet. This says nothing about the safety of a production system.

22 tests in `tests/test_esg_p09_tls.py`. Between the two programs stands a line that can listen, change bytes and cut (`tests/tls_lab.py`).

| Demand | Tried | Result |
|---|---|---|
| Valid certificate | Issued by a known test authority | Readings arrive |
| Expired | Also: not yet valid | Refused before anything is sent |
| Invalid | Made out to another host; signed by itself | Refused |
| Unknown authority | Also: another authority with the same name; the authorities of the operating system | Refused |
| Withdrawn | A certificate on a list of withdrawn ones; a list without this certificate; a gateway key that was withdrawn | Refused; passes; refused, and the message is kept |
| Repeated messages | Recorded bytes sent again; the same message sent again by somebody inside | No effect; stored once |
| Changed messages | One byte changed on the way | The connection breaks, nothing is stored |
| Interruptions | The answer is lost; cut in the middle; the service is away | The message stays in the folder, is sent again and stored once |
| Listening | Everything on the line is recorded | Neither key nor readings are in it |
| Old versions | TLS below 1.2, plain text | No answer |

**The gateway never tries without encryption.** A certificate problem leaves the message in the folder. While gate G00-B is closed, the program connects to its own computer only, and a test makes sure of it.

**At the entrance.** With `ESG_ENV=production` readings over an open line are refused (`HTTPS_NEEDED`). Behind a proxy the service sees only what the proxy tells it. That has to be tested with the real proxy.

No external service was contacted, and no old key was used. The lists of withdrawn certificates come from a file; the gateway does not fetch them itself.
