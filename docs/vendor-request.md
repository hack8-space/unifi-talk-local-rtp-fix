# Requested native improvements

The goal is to retire this workaround. Two core requests: provider-aware local/public RTP advertisement and an outbound number format that preserves the originally dialed digits (including star-prefixed extensions and service codes). The latter should also work for consultation calls and transfers, with explicit emergency routing and existing restrictions preserved.

![Provider-specific RTP UI concept](images/05-provider-setting-concept.png)

Additional requests: an explicit third-party-only operating mode to disable unused cloud-provider health checks; per-account registration status and SIP error details; native G.722 HD Voice. In the test configuration, four unregistered gateways sent periodic SIP health checks (configured 25-second intervals). The remote peer can see the public source address; actual retention or processing is unknown. No claim of misuse. G.722 was not listed in the running FreeSWITCH codec list.

Additional interoperability issue for investigation: Smart Attendant / IVR with the tested FRITZ!Box SIP integration. After ordinary two-way audio was restored, the operator observed DTMF delivery only after call termination. All attempted remedies failed. Please investigate live DTMF handling between Talk and local PBXs, including the negotiated transport and event timing. The responsible component has not been established, and the RTP proxy does not address this problem.

Related official documentation and discussions:
- https://help.ui.com/hc/en-us/articles/18020323453847-Adding-a-Third-Party-SIP-Provider-to-UniFi-Talk
- https://community.ui.com/releases/UniFi-Talk-Application-5-4-5/c92867c0-95b1-4fc3-8d42-81ca0a36910b
- https://community.ui.com/questions/10ca2a72-0d44-4022-b784-966a6e309558
