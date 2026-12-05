# HACK8 — UniFi Talk Local RTP Fix

An unofficial, temporary workaround for incorrect RTP address advertisement when UniFi Talk uses a **local third-party SIP server** while the console has a public WAN IP.

> **Administrator-only / experimental.** This modifies a vendor-managed configuration on a production gateway. Read the entire installation and removal instructions first. No automatic installer, no additional packages, no telemetry. Keep independent working telephony available. Do not rely on this workaround for emergency calling. Remove it when a native vendor solution is available.

> **Important: Smart Attendant / IVR does not work through the tested FRITZ!Box SIP path.** Ordinary two-way voice calls work with this RTP fix, but Smart Attendant cannot reliably receive caller keypad input (DTMF) during the call. In subsequent troubleshooting, the operator observed DTMF being delivered only after the call had ended; all attempted remedies were unsuccessful. The underlying cause and affected DTMF transport mode have not been established here. **If Smart Attendant is a requirement, we recommend using a supported external SIP provider directly with UniFi Talk instead of this FRITZ!Box integration.** Confirm DTMF and IVR behavior with that provider before deployment; this alternative was not validated in our tests. This limitation applies to our tested setup and is not a claim about every FRITZ!Box, firmware version or SIP provider.

## Why this exists

After years of unsuccessful attempts to integrate local telephony, ageing cordless handsets (Siemens Gigaset SL1) made a new attempt worthwhile. The test installation uses a provider-supplied FRITZ!Box 6591 Cable, because direct Vodafone SIP credentials are not available to the operator. Existing FRITZ!Fon/DECT devices and a door intercom may continue to use the FRITZ!Box. These are local circumstances, not requirements of this fix. The intercom and cross-PBX call transfers are not yet validated.

## The problem and the fix

All three SIP accounts registered; incoming and outgoing calls rang but audio failed. FreeSWITCH advertised its public WAN IP in the external SIP leg's SDP even though its peer was local. An outbound echo call succeeded when `rtp_adv_audio_ip` was set explicitly to the local FreeSWITCH IP. The following profile-level setting then solved the issue without forcing a global public-IP replacement:

```xml
<param name="local-network-acl" value="rfc1918.auto"/>
```

UniFi Talk generates `external_talk` dynamically. The workaround intercepts only the configuration XML endpoint and inserts the missing setting. Dialplan and directory bindings remain untouched. Existing inbound signaling ACLs and public RTP/SIP parameters are preserved.

![XML proxy architecture](docs/images/01-xml-proxy.png)

![XML fallback](docs/images/03-xml-fallback.png)

## Tested scope

UDM Pro, UniFi Talk 5.4.11, FRITZ!Box 6591 Cable, Python 3.13.5, FreeSWITCH 1.11.4-release (as reported in call logs), December 5, 2026. The original prototype and the exact published `src/proxy.py` were tested on the UDM. The published code passed eight on-device protection checks, normal incoming/outgoing calls, recovery from SIGKILL, native XML fallback, rollback (which reproduced the original audio failure), reinstallation and a full console reboot followed by a successful remote echo and matching SHA-256. Normal calls were verified on this code before the final reboot; a separate repeat of both normal call directions after that reboot has not been reported. See [validation](docs/validation.md).

The operator subsequently reported ten separately registered numbers using unique SIP credentials. This is not a ten-call trunk: the FRITZ!Box 6591 Cable supports up to four VoIP connections, and an external call through an attached IP telephone consumes two. Consequently, at most two such calls can be active concurrently, subject to the provider and other active calls. The operator also observed this two-call limit. This is a FRITZ!Box capacity limit, not a UniFi Talk or workaround limit. See [FRITZ! knowledge base #421](https://uk.fritz.com/service/knowledge-base/dok/FRITZ-Box-6591-Cable/421_Maximum-number-of-calls-over-the-FRITZ-Box/). Ten simultaneous calls and individual end-to-end testing of every registered number were not performed.

The `rfc1918.auto` ACL applies to the whole external SIP profile, not to one provider. Parallel public/private providers have not been tested. Private addressing is not itself a security boundary. Do not disable signaling ACLs or expose SIP ports to the Internet. Native fallback maintains configuration retrieval, not guaranteed audio when the proxy is unavailable. Firmware or Talk updates may overwrite files. No claim of emergency-call compatibility or continuous availability is made.

## Why no automatic installer?

We deliberately require administrators to read and run each step individually, with expected results and a rollback path. This is a root-level change on a gateway, not an ordinary desktop application. You do not need to understand every line of Python to follow the procedure, but you should understand which service or file a command affects and how to undo it. SSH is needed for installation and maintenance only; it can be disabled again afterwards. No `curl | sh`, no automatic updates, no background modification of vendor files.

## Documentation

- [Manual installation and checks](docs/installation.md)
- [Remote echo and post-update diagnostics](docs/diagnostics.md)
- [Removal and rollback](docs/removal.md)
- [Anonymized FRITZ!Box example](docs/fritzbox-example.md)
- [Validation and limitations](docs/validation.md)
- [Native improvements requested](docs/vendor-request.md)

## Known separate issues: dialing and Smart Attendant

With `+E.164`, `**612` became `+**612`. Selecting `E.164` allowed internal FRITZ!Box calls but public calls in our test did not complete. Keep `+E.164` for the tested public-call configuration. This project intentionally does not rewrite dial strings or modify Talk's event-socket backend. Local number normalization, internal transfers and emergency calling need separate vendor attention.

Smart Attendant / IVR is a separate unresolved interoperability issue: see the [DTMF validation result](docs/validation.md#smart-attendant--dtmf). This project fixes RTP address advertisement only; it does not fix DTMF delivery or promise feature-complete PBX integration.

## License

MIT for the original HACK8 code and documentation. No Ubiquiti binaries, vendor configuration dumps, credentials, actual subscriber numbers or third-party PDF are distributed. UniFi, FRITZ!Box and other names are used solely to identify compatible products. No affiliation or endorsement implied.
