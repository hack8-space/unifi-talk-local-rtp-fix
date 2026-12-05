# Manual installation

Only for experienced administrators with root SSH access, a current console backup, an independent way to make calls, and a maintenance window. The commands below assume Bash. Do not copy entire pages into a terminal. Stop on any unexpected output. Do not apply to a newer version blindly. The exact published proxy was tested on the reference hardware; other builds are not validated. If an ACL is already present, stop and investigate the native implementation.

> **Before installing:** Smart Attendant (IVR) failed in the tested FRITZ!Box setup even after the RTP fix. DTMF was observed only after call termination; troubleshooting did not resolve it. If you require Smart Attendant, choose a supported external SIP provider connected directly to Talk and validate keypad input before relying on it. Do not install this workaround expecting it to fix IVR. See [validation](validation.md#smart-attendant--dtmf).

## 0. SSH and why there is no installer

This is deliberately a manual guide, not a one-click installer. The console is a production gateway; root SSH commands can affect networking and telephony for everyone. Understanding the purpose, expected result and rollback of each step is more important than knowing every detail of Python or FreeSWITCH. Copy one block at a time, read it first, inspect the output, and stop if it differs from the expected result. Assistance from a human or AI does not replace checking commands and results. Do not pipe downloaded scripts into a root shell.

Enable **console SSH** only for the maintenance session using UniFi OS settings (not the SSH setting for managed switches/APs). Use a trusted management network and an authorized administrator account; never expose SSH on the WAN. Connect from your workstation using the actual console management address, e.g. `ssh root@192.168.100.1` on the illustrated network. Verify the host key independently and use your configured authentication method. See [Ubiquiti SSH documentation](https://help.ui.com/hc/en-us/articles/204909374-Connecting-to-UniFi-with-Debug-Tools-SSH). Disable SSH again when maintenance is complete. The systemd service does not depend on an SSH session. Keep console access and rollback options available before restarting anything.

Read [the example network and firewall requirements](fritzbox-example.md) and [removal](removal.md) before making any changes. Registration, routing and security rules are prerequisites, not things the proxy automatically configures. No WAN port forwarding is required for the local SIP example.

## 1. Diagnose first

```sh
python3 --version
command -v python3
systemctl is-active freeswitch.service unifi-talk.service
fs_cli -x "sofia status profile external_talk"
fs_cli -x "sofia status gateway"
fs_cli -x "acl 192.168.200.2 rfc1918.auto"
ss -ltnp | grep ':3424'
```

Replace `192.168.200.2` with your local SIP peer. Expect `true` for the ACL and no listener on 3424. The example uses `/usr/bin/python3`; verify the path. Review the active SIP profile's SIP/RTP and external addresses. Never post raw XML: the configuration contains cleartext SIP passwords. Use the filtered check below instead.

```sh
fs_cli -x "xml_locate configuration configuration name sofia.conf" | python3 -c '
import sys, xml.etree.ElementTree as ET
for p in ET.parse(sys.stdin).findall(".//profile"):
    print(p.get("name"))
    for a in p.findall("settings/param"):
        if a.get("name") in ("local-network-acl", "rtp-ip", "apply-inbound-acl"):
            print(" ", a.get("name"), "=", a.get("value"))
'
```

Expected baseline: `external_talk` lacks `local-network-acl`; `internal` retains its existing ACL. If SIP registration or basic routing fails, fix that separately. Optional A/B echo diagnostic (substitute your actual gateway, own test number and local FreeSWITCH IP; may incur call charges):

```sh
fs_cli -x "originate {ignore_early_media=true,originate_timeout=15}sofia/gateway/EXAMPLE_GATEWAY/YOUR_TEST_NUMBER &echo()"
fs_cli -x "originate {ignore_early_media=true,originate_timeout=15,rtp_adv_audio_ip=192.168.100.1}sofia/gateway/EXAMPLE_GATEWAY/YOUR_TEST_NUMBER &echo()"
```

Only proceed if the failure pattern fits: baseline no audio, explicit local address works. No emergency or premium numbers.

## 2. Create files directly in the SSH session

No file transfer, package install, Git client or automated installer is needed. The blocks below contain the same code as the separately reviewable repository files. Read each block before pasting it. Use a fresh installation only: if any of the paths already exist, stop and inspect your existing installation, rather than overwriting it or its backup.

```sh
ls -ld /data/talk-rtp-proxy /etc/systemd/system/talk-rtp-proxy.service
```

Both should be absent for a fresh installation. Verify the original configuration path exists and the expected source binding is present. Stop if anything differs. Record the vendor package version for future removal checks:

```sh
dpkg-query -W freeswitch-unifi-talk
install -d -m 700 /data/talk-rtp-proxy
cp -p /etc/freeswitch/autoload_configs/xml_curl.conf.xml /data/talk-rtp-proxy/xml_curl.original.xml
```

Create the proxy from the reviewed source (this is the tested public proxy, not a downloaded script executed blindly):

```sh
cat > /data/talk-rtp-proxy/proxy.py <<'PYCODE'
#!/usr/bin/env python3
"""Loopback-only XML configuration proxy for UniFi Talk.
Public candidate based on the on-device validated prototype. No payload logging.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

PATH = "/api/pbx/configuration"


def patch_configuration(data):
    # Other configuration responses must remain byte-for-byte unchanged.
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return data
    settings = root.find(
        ".//configuration[@name='sofia.conf']"
        "/profiles/profile[@name='external_talk']/settings"
    )
    if settings is None:
        return data
    param = settings.find("param[@name='local-network-acl']")
    # Do not overwrite a vendor-provided ACL after an update.
    if param is not None:
        return data
    ET.SubElement(settings, "param", name="local-network-acl", value="rfc1918.auto")
    return ET.tostring(root, encoding="utf-8")


class Proxy(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if urlsplit(self.path).path != PATH:
            self.send_error(404)
            return
        conn = HTTPConnection("127.0.0.1", 3423, timeout=5)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 <= length <= 4 * 1024 * 1024:
                self.send_error(413)
                return
            self.connection.settimeout(10)
            body = self.rfile.read(length)
            conn.request("POST", self.path, body, {
                "Content-Type": self.headers.get(
                    "Content-Type", "application/x-www-form-urlencoded")
            })
            response = conn.getresponse()
            data = response.read()
            if response.status == 200:
                data = patch_configuration(data)
            self.send_response(response.status)
            self.send_header("Content-Type", response.getheader("Content-Type", "text/xml"))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception:
            # Never include upstream XML, headers or credentials in logs/errors.
            try:
                self.send_error(502, "Upstream error")
            except OSError:
                pass
        finally:
            conn.close()


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 3424), Proxy).serve_forever()
PYCODE
chmod 600 /data/talk-rtp-proxy/proxy.py
sha256sum /data/talk-rtp-proxy/proxy.py
python3 -m py_compile /data/talk-rtp-proxy/proxy.py
```

Expected SHA-256: `1aa364a32be7a9e47735471c0bcad0738b4e82ae3567d339195a8da240ea8326`. Syntax check should produce no output. Stop if the hash differs.

Create the readiness check and verify syntax:

```sh
cat > /data/talk-rtp-proxy/healthcheck.py <<'PYCODE'
import socket
import time
import sys

for _ in range(10):
    try:
        with socket.create_connection(("127.0.0.1", 3424), timeout=1):
            sys.exit(0)
    except OSError:
        time.sleep(0.5)

sys.exit(1)
PYCODE
chmod 600 /data/talk-rtp-proxy/healthcheck.py
python3 -m py_compile /data/talk-rtp-proxy/healthcheck.py
```

The systemd unit below assumes `/usr/bin/python3`, as verified on the reference UDM. Stop if your interpreter differs; inspect and adapt intentionally. The readiness check only waits for the proxy listener, not for the Talk API. This prevents a boot-order dependency cycle.

```sh
cat > /etc/systemd/system/talk-rtp-proxy.service <<'UNIT'
[Unit]
Description=UniFi Talk Local RTP Fix
StartLimitIntervalSec=0
Before=freeswitch.service
RequiresMountsFor=/data/talk-rtp-proxy

[Service]
Type=exec
ExecStart=/usr/bin/python3 /data/talk-rtp-proxy/proxy.py
ExecStartPost=/usr/bin/python3 /data/talk-rtp-proxy/healthcheck.py
Restart=always
RestartSec=2
TimeoutStartSec=15
NoNewPrivileges=true
UMask=0077

[Install]
WantedBy=freeswitch.service
UNIT
chmod 644 /etc/systemd/system/talk-rtp-proxy.service
systemd-analyze verify /etc/systemd/system/talk-rtp-proxy.service
```

Check that verification reports no errors before continuing:

```sh
systemctl daemon-reload
systemctl enable --now talk-rtp-proxy.service
systemctl is-active talk-rtp-proxy.service
ss -ltnp | grep ':3424'
```

Expect `active` and only a loopback listener. If the service fails, inspect `journalctl -u talk-rtp-proxy.service -n 25 --no-pager` and stop it. Do not modify the XML endpoint yet.

## 3. Test proxy independently

```sh
curl -fsS --max-time 8 \
  -d 'section=configuration&tag_name=configuration&key_name=name&key_value=sofia.conf' \
  http://127.0.0.1:3424/api/pbx/configuration | python3 -c '
import sys, xml.etree.ElementTree as ET
for p in ET.parse(sys.stdin).findall(".//profile"):
    a=next((x for x in p.findall("settings/param") if x.get("name")=="local-network-acl"), None)
    print(p.get("name"), a.get("value") if a is not None else "not set")
'
```

Expect `external_talk rfc1918.auto` and `internal localnet.auto` (or its original ACL). The service readiness check verifies only TCP availability, not Talk API readiness, because FreeSWITCH starts before Talk.

![Startup order](images/02-systemd-startup.png)

## 4. Edit only the configuration binding

Review the existing structure without printing full configuration:

```sh
grep -E '<(/)?bindings?([ >])|name="(gateway-url|timeout)"' /etc/freeswitch/autoload_configs/xml_curl.conf.xml
```

Apply exactly the two changes tested during reinstallation: switch the unique configuration URL to 3424 and append a separate fallback binding at the end of `<bindings>`. The script validates expected structure and XML syntax before writing. Run only on the confirmed original, backed-up file; an assertion failure means stop and inspect, not bypass the check.

```sh
python3 - <<'PYCODE'
from pathlib import Path
import xml.etree.ElementTree as ET

p = Path("/etc/freeswitch/autoload_configs/xml_curl.conf.xml")
xml = p.read_text()

original = 'value="http://127.0.0.1:3423/api/pbx/configuration"'
proxy = 'value="http://127.0.0.1:3424/api/pbx/configuration"'

fallback = """
    <binding name="configuration-fallback">
      <param name="gateway-url" value="http://127.0.0.1:3423/api/pbx/configuration" bindings="configuration"/>
      <param name="timeout" value="10"/>
    </binding>
"""

assert xml.count(original) == 1
assert proxy not in xml
assert 'name="configuration-fallback"' not in xml
assert xml.count("</bindings>") == 1

xml = xml.replace(original, proxy, 1)
xml = xml.replace("</bindings>", fallback + "  </bindings>")

ET.fromstring(xml)
p.write_text(xml)

print("OK: Proxy and fallback configured")
PYCODE
```

```sh
diff -u /data/talk-rtp-proxy/xml_curl.original.xml /etc/freeswitch/autoload_configs/xml_curl.conf.xml
```

The only functional differences must be the primary configuration URL and the additional fallback. The `diff` command exits 1 when differences exist; this is expected. Preserve other vendor bindings and comments. Never paste an unredacted configuration into a public report.

Validate before restarting:

```sh
python3 -c 'import xml.etree.ElementTree as E; E.parse("/etc/freeswitch/autoload_configs/xml_curl.conf.xml"); print("XML OK")'
grep -E '<binding name=|name="gateway-url"' /etc/freeswitch/autoload_configs/xml_curl.conf.xml
fs_cli -x "show calls count"
```

If no active calls and the proxy is active, restart FreeSWITCH only:

```sh
systemctl restart freeswitch.service
systemctl is-active freeswitch.service
fs_cli -x "sofia status gateway"
```

`reloadxml` alone did not reinitialize `mod_xml_curl` on the tested build; module load/unload commands were unavailable. Do not weaken vendor sandbox settings.

## 5. Validate live XML, calls and fallback

Use the filtered `xml_locate` check from step 1: the external ACL must now be `rfc1918.auto`. Verify every intended SIP registration, repeat the baseline echo test without an override, and make normal inbound/outbound calls with audio both ways. Test any independent public SIP providers separately if present. A successful echo or voice call does not validate DTMF or Smart Attendant. The latter remains nonfunctional through the tested FRITZ!Box path; do not treat successful audio tests as IVR acceptance.

During a maintenance window with no calls, stop the proxy and repeat the filtered XML check. The original API should return the configuration (external ACL absent in the tested version). Immediately start the proxy and confirm the ACL returns. Do not restart FreeSWITCH while the proxy is intentionally stopped for this check.

```sh
systemctl stop talk-rtp-proxy.service
# Run filtered xml_locate check now.
systemctl start talk-rtp-proxy.service
# Run filtered xml_locate check again.
```

If the fallback fails, restore the original configuration using [removal](removal.md). Fallback does not guarantee working audio if an unpatched profile is loaded.

Finally verify service dependencies with `systemctl --no-pager show freeswitch.service -p After -p Wants` and plan a console reboot only if acceptable for all users. After reboot, verify services, bindings, ACL, registrations and calls again. After any Talk/OS update, follow the [post-update diagnostics](diagnostics.md#after-a-talk-or-unifi-os-update). Never blindly restore an old vendor configuration. Disable SSH again after successful maintenance.
