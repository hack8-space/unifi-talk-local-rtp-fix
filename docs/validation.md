# Validation record — 2026-12-05

Observed on the operator's UDM Pro, UniFi Talk 5.4.11, FRITZ!Box 6591 Cable, Python 3.13.5, FreeSWITCH 1.11.4-release (reported in logs). Tests are operator-reported from this installation; they are not vendor certification. The exact public `src/proxy.py` was manually entered over SSH, deployed and hash-verified after reboot:

```text
1aa364a32be7a9e47735471c0bcad0738b4e82ae3567d339195a8da240ea8326
```

| Test | Result |
|---|---|
| Initial registration | Three independent accounts registered |
| Echo without override before fix | No echo |
| Echo with explicit local RTP address before fix | Pass |
| Parallel test on 3425 | Canonical complete XML identical to live prototype on 3424 |
| On-device protection checks | 8/8 pass: add ACL, internal unchanged, idempotency, preserve vendor ACL, unrelated XML unchanged, malformed XML passed through, reject invalid endpoint, reject oversized request |
| Deploy exact candidate, verify SHA-256 | Pass |
| FreeSWITCH restart and registrations | Pass; three local gateways REGED |
| SIGKILL / systemd automatic restart | Pass; NRestarts=1, active, success |
| Remote echo after recovery | Pass |
| Normal incoming/outgoing calls and two-way audio | Pass on public code before final reboot |
| Native XML fallback (active / stopped / active) | Pass; all 8 gateways at that time returned each time |
| Functional removal | Original configuration restored, no echo again |
| Full removal and reinstallation | Service removed, directory moved to backup, restored local tested files, manual XML patch reapplied, remote echo passed |
| Full UDM Pro reboot | Pass; remote echo and identical SHA-256 confirmed after final reboot |
| Normal calls after final reboot | Separate repeat not reported; previously passed on same code |
| RAM snapshot on public code | 9,764,864 bytes (~9.31 MiB) |
| Later registration expansion | Operator reported ten unique SIP accounts registered; not every number call-tested |
| Concurrent calls | Operator reported two; FRITZ!Box device limitation, not measured Talk capacity |
| Mixed public/private SIP providers | Not tested |
| Talk/UniFi OS update persistence | Not tested; XML is package-owned, not a Debian conffile |
| Emergency calling / service codes | Not validated; no live emergency calls made |
| Cross-PBX transfer / door intercom | Not validated |
| Smart Attendant / DTMF through FRITZ!Box | **Fail**; later operator analysis observed DTMF only after call termination; all attempted remedies unsuccessful |
| Direct external SIP provider as alternative for Smart Attendant | Recommended for evaluation; not tested in this validation |

The operator subsequently reported ten separately registered numbers using unique SIP credentials. This is not a ten-call trunk: the FRITZ!Box 6591 Cable supports up to four VoIP connections, and an external call through an attached IP telephone consumes two. Consequently, at most two such calls can be active concurrently, subject to the provider and other active calls. The operator also observed this two-call limit. This is a FRITZ!Box capacity limit, not a UniFi Talk or workaround limit. See [FRITZ! knowledge base #421](https://uk.fritz.com/service/knowledge-base/dok/FRITZ-Box-6591-Cable/421_Maximum-number-of-calls-over-the-FRITZ-Box/). Ten simultaneous calls and individual end-to-end testing of every registered number were not performed.

Separate dialing experiments: `+E.164` added a leading plus to `**612` and did not connect; direct gateway echo to `**612` worked. `E.164` allowed internal calls but public mobile calls remained in EARLY until cancelled, with outgoing country-code digits but no plus. Calls to the Talk user's own DID were routed internally and returned USER_BUSY, not valid public fixed-line tests. A local subscriber-only number was normalized with +49 but without the configured area code. No explicit FRITZ!Box SIP rejection was captured for the failed mobile calls. Keep these distinctions in bug reports.

The dynamic dialplan delegates external call handling to `unifi-talk` on loopback TCP 8085. This project does not intercept that interface. `rfc1918.auto` has profile-wide effect; no claim that mixed providers work unchanged.

## Smart Attendant / DTMF

Later operator-reported testing on the same FRITZ!Box integration established an additional limitation: Smart Attendant (IVR) does not respond correctly to caller keypad input during the call. Analysis indicated that DTMF was transmitted/delivered only after the call had ended. All attempted fixes were unsuccessful. No raw DTMF trace, confirmed transport mode or definitive root-cause attribution is included in this release. The evidence does not establish whether the fault resides in the FRITZ!Box, Talk, the carrier path or their interaction.

Ordinary voice calls and the RTP address correction remain successfully validated. Smart Attendant must nevertheless be treated as **not supported by this tested integration**, not as a passed or merely untested feature. Users who require Smart Attendant should prefer a supported external SIP provider connected directly to UniFi Talk, and verify live DTMF/IVR navigation before relying on it. Direct-provider IVR operation has not been tested by HACK8 here. This documentation update does not change the tested source code, service unit or installation procedure.
