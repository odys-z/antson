'''
Upgrading an installed synode 0.8.0 with the package 0.8.2, as synodepy3's upgrade does it
(commands.update_srv()): the package brings bin/resource.json, the manifest, and its html-service.json,
the template; the installed html-service.json is made of the template and the installed values its
config_picks tell (ConfigPicks).

working folder: semantics.py3
'''
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, 'src')

from anson.io.odysz.anson import Anson
from semanticshare.io.oz.syn.pkgresource import PkgResources, ConfigPicks
from semanticshare.io.odysz.semantic.jserv import WebConfig
from semanticshare.io.oz.srv import WebAssets
from semanticshare.io.oz import srv

# the package 0.8.2's manifest, as jserv-album/src/main/resource.json
manifest_082 = '''{
  "type": "io.oz.syn.pkgresource.PkgResources",
  "files": {"synode": "bin/jserv-album-0.8.2.jar", "html-web": "bin/html-web-0.2.1.jar"},
  "versions": {"jar_ver": "0.8.2", "html_srver": "0.2.1"},
  "upgrade_from": {"min": "0.8.0"},
  "upgrader": {"min": "0.8.2"},
  "config_picks": {
    "WEB-INF/html-service.json": {
      "welcomepages":                  ["welcomepages"],
      "dynaResource.syn_jserv":        ["dynaResource.syn_jserv", "dynaResource.synode"],
      "dynaResource.pollInterval_snd": ["dynaResource.pollInterval_snd"]}}
}'''

# the package's html-service.json, as jserv-album/src/main/webapp/WEB-INF-0.8, the types semantic.jserv's
# since 0.8.3
template_082 = '''{
  "type": "io.odysz.semantic.jserv.WebConfig",
  "port": 8900,
  "paths": [{"type": "io.odysz.semantic.jserv.StaticResource", "path": "/*", "resource": "web-dist", "allowDir": false}],
  "startHandler": ["io.oz.srv.JservLocalHandler", "private/host.json"],
  "welcomepages": ["index.html"],
  "dynaResource": {"type": "io.odysz.semantic.jserv.DynaResource", "handler": "io.oz.sdoc.htmlsrv.ResPathsTier",
                   "syn_jserv": null, "pollInterval_snd": 3600, "resource": "respaths",
                   "danyroot": "pub", "allowDir": false}
}'''

# the installed 0.8.0's, written by its installer, and edited by the user
html_080 = '''{
  "type": "io.oz.srv.WebConfig",
  "port": 8900,
  "paths": [{"type": "io.oz.srv.ResPath", "path": "/", "resource": "web-dist", "allowDir": false}],
  "startHandler": null,
  "welcomepages": ["home.html"],
  "json_path": "a field no version knows now"
}'''


def write(path: str, text: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


class UpgradeTest(unittest.TestCase):

    def testUpgrade080to082(self):
        Anson.java_src('semanticshare')

        # the installed 0.8.0, no manifest yet; the upgrade keeps its html-service.json in a backup
        root = tempfile.mkdtemp(prefix='synode-0.8.0-')
        backup = os.path.join(root, 'backup', 'WEB-INF', 'html-service.json')
        write(backup, html_080)
        self.assertFalse(os.path.exists(os.path.join(root, 'bin', 'resource.json')))

        # 1. the package 0.8.2 is unpacked: bin/resource.json, and the template
        resource_json = os.path.join(root, 'bin', 'resource.json')
        html_json = os.path.join(root, 'WEB-INF', 'html-service.json')
        write(resource_json, manifest_082)
        write(html_json, template_082)

        pkg = PkgResources.load(resource_json)
        self.assertIsNone(pkg.refuses_upgrader('0.8.2'))
        self.assertIn('older than 0.8.2', pkg.refuses_upgrader('0.8.1'))
        self.assertIsNone(pkg.refuses('0.8.0'))

        # 2. html-service.json: the template, with the user's values picked
        kept, skipped = pkg.pick_config('WEB-INF/html-service.json', html_json, backup)
        self.assertEqual(['welcomepages'], kept)
        self.assertEqual([], skipped)

        with open(html_json, encoding='utf-8') as f:
            html = json.load(f)
        # the user's value
        self.assertEqual(['home.html'], html['welcomepages'])
        # the new version's: the paths, with the new type, the start handler
        self.assertEqual('io.odysz.semantic.jserv.StaticResource', html['paths'][0]['type'])
        self.assertEqual('/*', html['paths'][0]['path'])
        self.assertEqual('io.oz.srv.JservLocalHandler', html['startHandler'][0])
        # a missing field, with its default values
        self.assertEqual('io.oz.sdoc.htmlsrv.ResPathsTier', html['dynaResource']['handler'])
        self.assertEqual(3600, html['dynaResource']['pollInterval_snd'])
        self.assertEqual('pub', html['dynaResource']['danyroot'])
        # a field no version knows now is gone
        self.assertNotIn('json_path', html)

        # 3. it's html-web 0.2.1's configuration, for the installer to fill the computed values
        cfg = Anson.from_file(html_json)
        self.assertIsInstance(cfg, WebConfig)
        self.assertIsNone(cfg.dynaResource.syn_jserv)

        # an earlier version's file, its types io.oz.srv.*, still read (e.g. the installed one, before upgraded)
        write(backup + '.old', html_080)
        old = Anson.from_file(backup + '.old')
        self.assertIsInstance(old, WebConfig)
        self.assertIsInstance(old, srv.WebConfig)
        self.assertEqual(['home.html'], old.welcomepages)

        # 4. a renamed field: a developer's 0.8.2 with dynaResource.synode, and a value of another kind
        mine = json.loads(template_082)
        mine['dynaResource'].pop('syn_jserv')
        mine['dynaResource']['synode'] = 'http://127.0.0.1:8964/jserv-album'
        mine['dynaResource']['pollInterval_snd'] = '1h'
        write(backup, json.dumps(mine))
        write(html_json, template_082)

        kept, skipped = pkg.pick_config('WEB-INF/html-service.json', html_json, backup)
        self.assertEqual(['welcomepages', 'dynaResource.syn_jserv (was dynaResource.synode)'], kept)
        self.assertEqual(['dynaResource.pollInterval_snd (yours is text, now number)'], skipped)
        with open(html_json, encoding='utf-8') as f:
            html = json.load(f)
        self.assertEqual('http://127.0.0.1:8964/jserv-album', html['dynaResource']['syn_jserv'])
        self.assertEqual(3600, html['dynaResource']['pollInterval_snd'])

    def testWebAssets(self):
        '''
        The list of album-web's builds, web-dist/webpack-assets.json, as its webpack.config.js writes it:
        the files packed as .gz only; and html-service.json's start handlers, kept by the installer.
        '''
        Anson.java_src('semanticshare')

        with tempfile.TemporaryDirectory() as root:
            lst = os.path.join(root, WebAssets.json)
            with open(lst, 'w', encoding='utf-8') as f:
                json.dump({
                    "type": "io.oz.srv.WebAssets",
                    "development": ["fonts/a.ttf", "fonts/a.ttf.gz", "fonts/a.woff2",
                                    "portfolio.min.js", "portfolio.min.js.gz", "portfolio.min.js.map"],
                    "production": ["portfolio.prod.min.js", "portfolio.prod.min.js.gz"]}, f, indent=2)

            assets: WebAssets = Anson.from_file(lst)
            self.assertIsInstance(assets, WebAssets)
            self.assertEqual(['fonts/a.ttf', 'portfolio.min.js', 'portfolio.prod.min.js'], assets.gz_only())
            self.assertEqual(['web-dist/fonts/a.ttf', 'web-dist/portfolio.min.js', 'web-dist/portfolio.prod.min.js'],
                             assets.gz_only('web-dist'))

            # only one build
            assets.production = None
            self.assertEqual(['fonts/a.ttf', 'portfolio.min.js'], assets.gz_only())
            self.assertEqual([], WebAssets().gz_only('web-dist'))

            # html-service.json: the start handlers, a list of lists, are kept when the installer writes it
            html = os.path.join(root, 'html-service.json')
            with open(html, 'w', encoding='utf-8') as f:
                f.write(template_082.replace(
                    '"startHandler": ["io.oz.srv.JservLocalHandler", "private/host.json"]',
                    '"startHandlers": [["io.oz.srv.WebAssetsHandler"], ["io.oz.srv.JservLocalHandler", "private/host.json"]]'))

            cfg: WebConfig = Anson.from_file(html)
            self.assertIsNone(cfg.startHandler)
            cfg.port = 8901
            cfg.toFile(html)

            with open(html, encoding='utf-8') as f:
                saved = json.load(f)
            self.assertEqual([['io.oz.srv.WebAssetsHandler'], ['io.oz.srv.JservLocalHandler', 'private/host.json']],
                             saved['startHandlers'])
            self.assertEqual(8901, saved['port'])


    def testPickIntoMap(self):
        '''
        The desktop's flat device moves into domains, under the installed domain, a key with dots;
        domain and synode_id keep their names.
        '''
        fields = {'domain'   : ['domain'],
                  'synode_id': ['synode_id'],
                  'domains'  : ['domains'],
                  'domains[{domain}].profile.device.id': ['device']}
        ConfigPicks.check({'desktop/settings/app-settings.json': fields})

        template = {'type': 'io.oz.anclient.app.DesktopSettings',
                    'domain': '', 'synode_id': '', 'domains': {}, 'wsport': 8700}
        installed = {'type': 'io.oz.anclient.app.DesktopSettings',
                     'domain': 'zsu.dev', 'synode_id': 'X29', 'device': 'X290001', 'wsport': 8701}

        cfg, kept, skipped = ConfigPicks.pick(template, installed, fields)
        self.assertEqual('zsu.dev', cfg['domain'])
        self.assertEqual('X29', cfg['synode_id'])
        self.assertEqual({'zsu.dev': {'profile': {'device': {'id': 'X290001'}}}}, cfg['domains'])
        self.assertEqual(8700, cfg['wsport'])            # not picked: the template's
        self.assertNotIn('device', cfg)                    # not in the template: dropped
        self.assertIn('domains[{domain}].profile.device.id (was device)', kept)
        self.assertEqual([], skipped)

        # an upgraded file again: domains is picked whole, and the map's device too, the same
        again, kept, skipped = ConfigPicks.pick(template, cfg, fields)
        self.assertEqual(cfg['domains'], again['domains'])

        # a blank domain: the device is not picked, and listed as not taken
        cfg, kept, skipped = ConfigPicks.pick(template, dict(installed, domain=' '), fields)
        self.assertEqual({}, cfg['domains'])
        self.assertEqual(['device (no value of domain for domains[{domain}].profile.device.id)'], skipped)

        # reading from a map: a name with a placeholder
        cfg, kept, _ = ConfigPicks.pick({'uid': ''}, {'domain': 'a.b', 'domains': {'a.b': {'uid': 'ody'}}},
                                        {'uid': ['domains[{domain}].uid']})
        self.assertEqual('ody', cfg['uid'])

    def testPickPaths(self):
        self.assertEqual([('domains', False), ('{domain}', True), ('profile', False), ('id', False)],
                         ConfigPicks.keys('domains[{domain}].profile.id'))
        self.assertEqual([('a', False), ('x.y', True), ('b', True)], ConfigPicks.keys('a[x.y][b]'))
        self.assertEqual(['dynaResource', 'syn_jserv'],
                         ConfigPicks.resolve('dynaResource.syn_jserv', {})[0])
        for bad in ['domains.{domain}.id', 'a..b', 'a.', '.a', 'a[]', 'a[b', 'a]b', 'a[b]c', '']:
            with self.assertRaises(ValueError, msg=bad):
                ConfigPicks.keys(bad)
        with self.assertRaises(ValueError):
            ConfigPicks.check({'f.json': {'domains.{domain}.id': ['device']}})
        with self.assertRaises(ValueError):    # a placeholder must be resolved before get()
            ConfigPicks.get({}, 'domains[{domain}]')


if __name__ == '__main__':
    unittest.main()
