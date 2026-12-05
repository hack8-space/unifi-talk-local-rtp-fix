import unittest
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from proxy import patch_configuration

BASE = b'<document type="freeswitch/xml"><section name="configuration"><configuration name="sofia.conf"><profiles><profile name="external_talk"><gateways><gateway name="test"><param name="password" value="dummy"/></gateway></gateways><settings><param name="rtp-ip" value="192.168.100.1"/><param name="ext-rtp-ip" value="203.0.113.2"/><param name="apply-inbound-acl" value="talk_acl"/></settings></profile><profile name="internal"><settings><param name="local-network-acl" value="localnet.auto"/></settings></profile></profiles></configuration></section></document>'

class PatchTests(unittest.TestCase):
    def test_patch(self):
        root = ET.fromstring(patch_configuration(BASE))
        ext = root.find(".//profile[@name='external_talk']")
        vals = {p.get('name'): p.get('value') for p in ext.findall('settings/param')}
        self.assertEqual(vals['local-network-acl'], 'rfc1918.auto')
        self.assertEqual(vals['ext-rtp-ip'], '203.0.113.2')
        self.assertEqual(vals['apply-inbound-acl'], 'talk_acl')
        self.assertEqual(ext.find('.//param[@name="password"]').get('value'), 'dummy')
        self.assertEqual(root.find('.//profile[@name="internal"]/settings/param').get('value'), 'localnet.auto')
    def test_idempotent(self):
        patched = patch_configuration(BASE)
        self.assertEqual(patch_configuration(patched), patched)
    def test_vendor_acl_preserved(self):
        data = BASE.replace(b'<settings>', b'<settings><param name="local-network-acl" value="vendor-acl"/>', 1)
        self.assertEqual(patch_configuration(data), data)
    def test_unrelated_xml(self):
        data = b'<document><section name="configuration"><configuration name="other.conf"/></section></document>'
        self.assertEqual(patch_configuration(data), data)
    def test_invalid_xml(self):
        self.assertEqual(patch_configuration(b'not XML'), b'not XML')
    def test_no_external_profile(self):
        data = BASE.replace(b'external_talk', b'other')
        self.assertEqual(patch_configuration(data), data)

if __name__ == '__main__':
    unittest.main()
