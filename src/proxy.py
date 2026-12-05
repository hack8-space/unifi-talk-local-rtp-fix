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
