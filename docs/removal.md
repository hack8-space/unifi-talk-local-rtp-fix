# Rollback and removal

Use a maintenance window, current backup and independent telephony. Never restore an old complete XML file over a newer vendor version. First compare package version and the current file to the saved original. If the same version and only the documented changes exist, use the saved original. Otherwise manually reverse only the two changes: configuration URL 3424 -> 3423 and `configuration-fallback` (if still present). Preserve vendor changes. Do not overwrite a newly provided native ACL.

## Same unchanged package version

```sh
diff -u /data/talk-rtp-proxy/xml_curl.original.xml /etc/freeswitch/autoload_configs/xml_curl.conf.xml
fs_cli -x "show calls count"
```

Proceed only when no calls are active and the differences are exactly the documented ones. Restore and check the original XML:

```sh
cp -p /data/talk-rtp-proxy/xml_curl.original.xml /etc/freeswitch/autoload_configs/xml_curl.conf.xml
cmp /data/talk-rtp-proxy/xml_curl.original.xml /etc/freeswitch/autoload_configs/xml_curl.conf.xml
python3 -c 'import xml.etree.ElementTree as E; E.parse("/etc/freeswitch/autoload_configs/xml_curl.conf.xml"); print("XML OK")'
```

Expect no output from `cmp`. The live file must remain readable by FreeSWITCH; the tested vendor pre-start sets ownership. Do not weaken security. With the tested native XML fallback present in the running process, stop/disable the proxy and restart FreeSWITCH to activate the restored binding:

```sh
systemctl disable --now talk-rtp-proxy.service
systemctl restart freeswitch.service
systemctl is-active freeswitch.service
fs_cli -x "sofia status gateway"
```

Verify the original API is in use, the proxy is inactive/disabled and 3424 is no longer listening. Repeat the remote echo and normal call checks. On an affected build the original audio problem may return; that happened during our controlled rollback. After a native vendor fix, expect working native audio instead. Keep independent telephony available.

For complete removal, move the inactive service and data directory into a root-only archive rather than immediately deleting them:

```sh
BACKUP_DIR=$(mktemp -d /data/talk-rtp-release-backup.XXXXXX)
chmod 700 "$BACKUP_DIR"
mv /etc/systemd/system/talk-rtp-proxy.service "$BACKUP_DIR/deinstalled.service"
mv /data/talk-rtp-proxy "$BACKUP_DIR/deinstalled"
systemctl daemon-reload
```

```sh
systemctl is-enabled talk-rtp-proxy.service
systemctl is-active talk-rtp-proxy.service
ls -ld /data/talk-rtp-proxy
ss -ltnp | grep ':3424'
```

Expect not-found, inactive, absent directory and no listener. Save backups privately; do not upload them to GitHub. When native operation has been verified, remove unneeded archives deliberately. If reinstalling, follow the manual installation using the current original vendor configuration; in the reference test we reused the already reviewed, hash-verified local source from a backup and reapplied the documented XML patch. No auto-installer is provided.
