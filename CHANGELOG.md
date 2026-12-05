# Changelog

## 0.1.0 — initial hardware-validated release candidate

- Document the validated local RTP ACL workaround and manual integration.
- Include loopback configuration proxy, systemd readiness check, native XML fallback, anonymized diagrams and removal instructions.
- Public proxy adds defensive XML handling and preserves existing ACLs. The exact proxy bytes were validated on the UDM, including eight protection checks, normal calls, forced process recovery, fallback, removal/reinstallation and post-reboot remote echo. See validation for remaining limitations.
- No dial-string manipulation or automatic installer.

- Documentation revision (2026-12-05): explicitly record failed Smart Attendant / DTMF operation through the tested FRITZ!Box integration. Recommend a direct supported SIP provider when IVR is required, subject to acceptance testing. No code, unit, image or installation-command changes.
