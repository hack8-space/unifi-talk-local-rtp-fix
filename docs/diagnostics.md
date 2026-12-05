# Remote echo and maintenance diagnostics

## Remote echo without a Talk handset

From an authorized SSH session on the UDM, run:

```sh
fs_cli -x "sofia status gateway"
```

Find your local provider account whose state is `REGED`. Use the gateway name after `external_talk::`, not the complete displayed string. For example, a gateway displayed as `external_talk::LocalPBX.3.EXAMPLE_SIP_USER_1` is addressed as `LocalPBX.3.EXAMPLE_SIP_USER_1`. Replace both placeholders below with that actual gateway and a phone number you control. The national format worked for the test FRITZ!Box. Other providers may need a different format. This places a real call, may incur charges and must not be used with emergency or premium numbers.

```sh
fs_cli -x "originate {ignore_early_media=true,originate_timeout=15}sofia/gateway/EXAMPLE_GATEWAY/YOUR_TEST_NUMBER &echo()"
```

Answer your test phone and speak. Hearing your own voice confirms that audio can travel in both directions on the tested provider leg. Hang up to terminate the test. The originate command may return after answer while the echo application continues on the call. The Talk handset need not be nearby and will not ring. This bypasses normal Talk number normalization and routing, so it is not a substitute for handset or transfer tests. Echo validates the audio path only, not DTMF, Smart Attendant or IVR menu navigation.

For the specific suspected wrong-advertised-address fault, repeat with the local FreeSWITCH RTP IP (illustrative address, replace it):

```sh
fs_cli -x "originate {ignore_early_media=true,originate_timeout=15,rtp_adv_audio_ip=192.168.100.1}sofia/gateway/EXAMPLE_GATEWAY/YOUR_TEST_NUMBER &echo()"
```

| Result | Interpretation |
|---|---|
| Baseline rings but no echo; override produces echo | Strong evidence of a wrong advertised RTP address in this topology |
| Both echo tests succeed | This specific fix may not be required |
| Neither test rings or echoes | Diagnose registration, routes, firewall, codec and SDP; do not assume the same bug |

After applying the workaround, repeat without the override. Then check ordinary inbound and outbound calls with two-way audio. After a rollback on the affected vendor build the baseline fault may return; after a native fix it should not.

## Smart Attendant / DTMF is a separate acceptance test

A successful echo does not mean that caller keypad events reach Smart Attendant during a call. In our later FRITZ!Box tests, DTMF was observed only after call termination and all attempted remedies failed. This RTP workaround is not a DTMF fix. If evaluating a different SIP provider or a future vendor version, use a test IVR and a number you control: verify that each key press selects the intended menu option while the call is active. Do not infer success from post-call events, ringing or two-way speech. If Smart Attendant is required, prefer a supported external SIP provider directly connected to Talk and verify this behavior before production use.

## Check live configuration and service

```sh
systemctl is-active talk-rtp-proxy.service freeswitch.service unifi-talk.service
systemctl is-enabled talk-rtp-proxy.service
systemctl show talk-rtp-proxy.service -p ActiveState -p SubState -p NRestarts -p Result -p MemoryCurrent
ss -ltnp | grep ':3424'
sha256sum /data/talk-rtp-proxy/proxy.py
```

Expected proxy hash for v0.1.0: `1aa364a32be7a9e47735471c0bcad0738b4e82ae3567d339195a8da240ea8326`. The proxy must listen on loopback only. Read the filtered XML check in the [installation guide](installation.md#1-diagnose-first); it does not print passwords. A full XML response contains credentials and must remain private.

## After a Talk or UniFi OS update

**Update persistence is unknown.** Reboot persistence was verified, not package-update persistence. The `freeswitch-unifi-talk` package owns the XML binding file, which was not registered as a Debian conffile. `/data` and the custom systemd unit may persist independently of that file. No automatic reapplication is provided.

1. Keep alternative working telephony available. Record the new package and Talk versions. Check the actual files and loaded XML, not just the proxy service status.
2. Inspect the native endpoint independently, even if the proxy is still active. The following prints only the external ACL, not credentials:

```sh
curl -fsS --max-time 8 -d 'section=configuration&tag_name=configuration&key_name=name&key_value=sofia.conf' http://127.0.0.1:3423/api/pbx/configuration | python3 -c '
import sys, xml.etree.ElementTree as ET
p = next((p for p in ET.parse(sys.stdin).findall(".//profile")
          if p.get("name") == "external_talk"), None)
if p is None:
    sys.exit("external_talk missing; stop and inspect new build")
a = next((a for a in p.findall("settings/param")
          if a.get("name") == "local-network-acl"), None)
print("Native ACL:", a.get("value") if a is not None else "not set")
'
```

3. If a native solution is available, remove the workaround using [removal](removal.md) and validate the native echo and regular calls. A present ACL is a reason to investigate, not proof by itself. A native solution may use a different parameter.
4. If the old bug persists, inspect compatibility and repeat the manual installation against the new vendor configuration only after taking a fresh backup. Never overwrite new vendor changes with an old full XML file. Do not restore or re-enable the fix blindly.
5. Recheck registrations, normal calls, fallback and restart behavior; record the actual results. Keep SSH disabled outside maintenance.

No update or reinstallation is performed automatically.
