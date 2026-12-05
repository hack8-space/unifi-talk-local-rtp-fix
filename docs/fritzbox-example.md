# Example topology (anonymized)

![Example topology](images/04-example-topology.png)

The test installation has two public addresses on a routed /30, plus a separate private routed connection to the FRITZ!Box. This is not a double-NAT example and is not required for all users. The private transit keeps SIP on a controlled local path while preserving the public WAN routing. All values below are illustrative and must be replaced with actual addresses. `203.0.113.0/24` is reserved for documentation (RFC 5737).

| Item | Example |
|---|---|
| Public /30 | 203.0.113.0/30 |
| FRITZ!Box public gateway | 203.0.113.1 |
| UDM WAN | 203.0.113.2 |
| Private transit | 192.168.200.0/30 |
| UDM transit | 192.168.200.1 |
| FRITZ!Box SIP | 192.168.200.2 |
| FreeSWITCH local IP | 192.168.100.1 |
| Talk phone | 192.168.100.10 |

> **Deployment limitation:** Smart Attendant / IVR is not functional through this tested FRITZ!Box SIP path despite working ordinary voice calls. The operator observed delayed DTMF delivery until the call ended; all attempted remedies failed. If caller menu navigation is required, we recommend a direct, supported external SIP provider with separately verified DTMF/IVR support. See [validation](validation.md#smart-attendant--dtmf).

## What is required, and what is specific to this installation?

The RTP workaround does not require a separate VLAN, a public /30, a static signaling port or any port forwarding as such. It requires a working SIP registration and bidirectional IP connectivity between the local SIP peer and the addresses/ports FreeSWITCH actually uses. The following segmentation is a deliberate design choice in the tested installation; other installations can use a directly reachable private network. Do not copy the topology if your WAN or ISP uses a different addressing scheme.

### Private transit VLAN and routing

1. In UniFi Network, create a dedicated routed network for the private FRITZ!Box connection (example `192.168.200.0/30`, gateway `.1`). Choose an unused VLAN ID, e.g. 200; it need not match the subnet. The private /30 is illustrative; if the FRITZ!Box does not accept that mask, use a supported, unused subnet consistently at both ends. Give the FRITZ!Box `.2` on this private link. Ensure the physical connection and port profile match your equipment: an access/native VLAN can deliver untagged traffic to a FRITZ!Box LAN port; do not assume the FRITZ!Box understands tagged VLANs. Avoid accidental L2 bridging between the private transit and the public WAN, and avoid competing DHCP servers. Exact switch port assignments depend on the installation.
2. Preserve the existing public /30 and default route. The public WAN interface and the private transit link are separate. No routing of the public WAN IP through the transit is required.
3. Add a static IPv4 return route in the FRITZ!Box (Home Network → Network → Network Settings → IPv4 Routes, UI varies): destination `192.168.100.1`, mask `255.255.255.255`, gateway `192.168.200.1`, enabled. This host route is needed in the illustrated topology because the SIP/RTP service uses the UDM's LAN address, not the transit interface address. A route to the whole LAN is not necessary for this specific service; other uses may require other routes.
4. Check from the UDM using `ip route get 192.168.200.2 from 192.168.100.1` and `ping -I 192.168.100.1 -c 3 192.168.200.2`. A failed ping can also mean ICMP filtering; test SIP separately. In our installation ping from the transit IP worked first, while ping from the FreeSWITCH IP and registration failed until the FRITZ!Box return route was added.

### Firewall and signaling port

The test installation restricts gateway access between networks by default. Allow only the required traffic, in the correct direction and firewall zone. The following are the relevant example flows, not a complete firewall ruleset:

| Source | Destination | Protocol / destination port | Purpose |
|---|---|---|---|
| UDM FreeSWITCH `192.168.100.1` | FRITZ!Box `192.168.200.2` | UDP 5060 | SIP registration and outbound calls |
| FRITZ!Box `192.168.200.2` | UDM FreeSWITCH `192.168.100.1` (Gateway/local zone) | UDP 6767 | Inbound SIP with static signaling port enabled |
| FRITZ!Box `192.168.200.2` | UDM FreeSWITCH `192.168.100.1` (Gateway/local zone) | UDP 16384–32768 | RTP, range allowed during our test |
| UDM FreeSWITCH | FRITZ!Box | UDP, negotiated media ports | Outbound RTP; allow required media flow based on SDP |
| Talk phone network | UDM Talk service | Existing Talk LAN rules | Device signaling/media; not changed by the fix |

Use stateful return traffic handling as applicable. Verify actual local RTP ranges and peer media destinations on your build, and inspect the existing rule order. Use the gateway/local destination zone, not a rule that only forwards traffic between clients. Do not assume the FRITZ!Box's negotiated media ports are the same as the FreeSWITCH range. The static signaling port is optional in general, but was intentionally enabled in this deployment to make the allow rule deterministic. Verify the binding with `ss -lunp | grep ':6767'`. The provider's signaling restriction must include only the intended SIP peer (`192.168.200.2/32` here). Enabling this restriction with the correct source resolved inbound SIP 403 in our test. The RTP ACL is address selection, not a replacement for the firewall or authentication.

**Port forwarding:** no WAN DNAT/port forwards, exposed-host setting, UPnP rule or remote FRITZ!Box SIP registration was needed for this private SIP path. A firewall allow rule for traffic destined to the UDM itself is not a port forward. Public provider deployments may have different documented requirements; follow the provider and [UniFi firewall documentation](https://help.ui.com/hc/en-us/articles/43476960093463-UniFi-Talk-Network-Firewall-Requirements) rather than applying these local rules to the WAN. Do not disable existing protections or create a blanket inter-VLAN allow rule. The public WAN arrangement is independent of this fix.

Create separate IP telephone accounts on the FRITZ!Box, assign allowed phone numbers, and keep Internet registration disabled. Example Talk configuration (UI labels may vary):

| Setting | Example |
|---|---|
| SIP proxy | 192.168.200.2:5060 |
| Per-number credentials | Enabled; unique credentials |
| Route incoming calls by username | Enabled |
| Register with provider | Yes |
| Realm / explicit registrar | Empty / not added |
| From domain | 192.168.200.2 |
| Contact host | sip-ip |
| Transport | UDP |
| Registration expiry | 120 s |
| Static signaling port | 6767 |
| Restrict signaling to provider IPs | 192.168.200.2/32 |
| Codec | PCMA |
| Outbound number format | +E.164 (public calls) |
| Outbound destination prefix | Empty |

The detailed A/B testing used three independent accounts, not a generic carrier trunk. The operator subsequently reported ten separately registered numbers using unique SIP credentials. This is not a ten-call trunk: the FRITZ!Box 6591 Cable supports up to four VoIP connections, and an external call through an attached IP telephone consumes two. Consequently, at most two such calls can be active concurrently, subject to the provider and other active calls. The operator also observed this two-call limit. This is a FRITZ!Box capacity limit, not a UniFi Talk or workaround limit. See [FRITZ! knowledge base #421](https://uk.fritz.com/service/knowledge-base/dok/FRITZ-Box-6591-Cable/421_Maximum-number-of-calls-over-the-FRITZ-Box/). Ten simultaneous calls and individual end-to-end testing of every registered number were not performed. Use placeholder account names such as `EXAMPLE_SIP_USER_1` in public reports. Provider-side call restrictions and emergency routing are separate matters. Keep an independent telephone available. DECT can remain on the FRITZ!Box, but internal calls from Talk require the separate dial-string issue to be addressed for convenient mixed use.
