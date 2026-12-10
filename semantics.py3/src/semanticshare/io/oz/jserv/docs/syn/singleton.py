# This Python file uses the following encoding: utf-8
import os
from dataclasses import dataclass
from datetime import timezone
from typing import List, overload, Optional
from datetime import datetime

from anson.io.odysz.anson import Anson
from anson.io.odysz.common import LangExt
from semanticshare.io.odysz.semantic.jprotocol import JProtocol

from semanticshare.io.oz.syn import Synode

jserv_sep = ' '
synode_sep = ':'

implISettingsLoaded : str = 'io.oz.syntier.serv.WebsrvLocalExposer'

syn_db = 'doc-jserv.db'
sys_db = 'jserv-main.db'
# semantic-doc's doc-tree db in the volume, doctree.jserv's DoctreeDBHelper.dbfile
doctree_db = 'doctree.db'

syntity_json = 'syntity.json'

webroot_hub = 'WEBROOT_HUB'

web_dist = 'web-dist'
'''
The web pages' folder in an installation, Java AppSettings.web_dist. html-service.json's paths can't refer
it, and have it as is.
'''

sdoc_template_root = f'{web_dist}/sdoc-template'
'''
The folder of semantic-doc's Sphinx templates, one folder per template id, Java AppSettings.sdocTemplateRoot's default.
'''

sdoc_template_id = 'rtd-0.8'
'''
The template semantic-doc's html is built with, Java AppSettings.sdocTemplateId's default.
'''

sdoc_sphinx = 'sphinx-build'
'''
The Sphinx command semantic-doc's html is built with, Java AppSettings.sdocSphinx's default, found in PATH.
'''


# TODO replace with JProtocol.urlroot
# jserv_url_path = 'jserv-album'
# """
#     jserv-album
# """

# TODO Move to io.odysz.semantic.jprotocol.JServUrl
def getJservUrl(https: bool, hostport: str):
    """
    :param https:
    :param hostport: ip-or-host:port, NOT ONLY PORT!
    :return: http(s)://ip-or-host:port/jserv-album
    """
    return f'{"https" if https else "http"}://{hostport}/{JProtocol.urlroot}'

# TODO Move to io.odysz.semantic.jprotocol.JServUrl
def getJservOption(synode: str, hostp: str, https: bool) -> str:
    """
    :param synode:
    :param hostp: ip-or-host:port
    :param https:
    :return: the jserv lines (option for Android scan)
    {synode}
    http(s)://ip-or-host:port/jserv-album
    """
    return f'{synode}\n{getJservUrl(https, hostp)}'

def valid_url_port(p: int):
    return 1024 <= p <= 65535;

class PortfolioException(Exception):
    """
    As upto Portfolio 0.7, there is no such equivalent in Java.
    date
    Thu 20 Feb 2025 11:52:06 AM AWST
    mvn dependency:tree
    [INFO] io.github.odys-z:jserv-album:jar:0.7.0
    [INFO] +- io.github.odys-z:docsync.jserv:jar:0.2.2-SNAPSHOT:compile
    [INFO] |  +- io.github.odys-z:semantic.DA:jar:1.5.18-SNAPSHOT:compile (version selected from constraint [1.5.18-SNAPSHOT,2.0.0-SNAPSHOT))
    [INFO] |  |  +- io.github.odys-z:semantics.transact:jar:1.5.58:compile (version selected from constraint [1.5.58,))
    [INFO] |  |  |  L io.github.odys-z:antson:jar:0.9.114:compile (version selected from constraint [0.9.111,))
    [INFO] |  +- io.github.odys-z:anclient.java:jar:0.5.16:compile (version selected from constraint [0.5.16,))
    [INFO] |  L io.github.odys-z:synodict-jclient:jar:0.1.6:compile (version selected from constraint [0.1.6,))
    [INFO] +- io.github.odys-z:syndoc-lib:jar:0.5.18-SNAPSHOT:compile
    [INFO] |  L io.github.odys-z:semantic.jserv:jar:1.5.16-SNAPSHOT:compile (version selected from constraint [1.5.16-SNAPSHOT,2.0.0-SNAPSHOT))
    [INFO] +- io.github.odys-z:albumtier:jar:0.5.0-SNAPSHOT:test
    """
    msg: str
    cause: object

    def __init__(self, msg: str, *args: object):
        super().__init__(args)
        self.msg = msg
        self.cause = None if args is None or len(args) == 0 else args[0]

    def __str__(self):
        return f'{self.msg}\n{self.cause if self.cause is not None else ""}'


jour0 = '1911-10-10'

@dataclass
class AppSettings(Anson):
    '''
    ISSUE TODO
    ==========

    Types can be merged?
    - io.oz.jserv.docs.singleton.AppSettings
    - io.odysz.jclient.AnclientSettings
    - io.oz.anclient.app.DesktopSettings
    '''
    market_id: str
    '''
    In 0.8.0, for client Apps. For the synode org, also required in Registry.org.
    '''
    market_name: str
    regiserv: str
    envars: dict
    startHandler: List[str]
    rootkey: Optional[str]
    installkey: Optional[str]

    volume: str
    vol_name: str
    localIp: str
    port: int
    webport: int
    webrootLocal: str
    reverseProxy: bool
    proxyIp: str
    '''
    The revers proxy
    '''
    proxyPort: int
    webProxyPort: int
    jservs: dict
    jserv_utc: str

    connIdleSnds: int
    centralPswd: str
    sandbox: Optional[str]

    sdocTemplateRoot: str
    '''
    The folder of semantic-doc's Sphinx templates, <root>/<template id>/, relative to the
    installation folder, or absolute. Since 0.8.2.
    '''
    sdocTemplateId: str
    '''
    The template a synode builds semantic-doc's html with. Since 0.8.2.
    '''
    sdocSphinx: str
    '''
    The Sphinx command semantic-doc's html is built with, e.g. <venv>/bin/sphinx-build, written by the
    installer and the upgrade (ISSUE sdoc-sphinx-venv). Since 0.8.2.
    '''

    def __init__(self):
        super().__init__()
        self.market_id = None
        self.market_name = None
        self.rootkey = None
        self.installkey = None
        self.volume = None
        self.vol_name = None
        self.localIp = None
        self.jservs = None
        self.connIdleSnds = None
        self.regiserv = None
        self.port = 8964
        self.webport = 8900
        self.reverseProxy = False
        self.proxyPort = 0
        self.proxyIp = None
        self.webProxyPort = 0

        self.envars = {}
        self.startHandler: List[str] = [implISettingsLoaded, f'{web_dist}/private/host.json']
        self.webrootLocal = f'http://suppress.warning:{self.webport}'

        self.jserv_utc = None
        self.centralPswd = None

        self.sandbox = None
        '''
        Java AppSettings.sandbox: None for a real synode; 'no-central' or 'isolated' for debugging
        a copy, which never contacts the central (nor, if 'isolated', the peers).
        The installers never set it, and the upgrade refuses a sandbox. Since 0.8.1.
        '''

        self.sdocTemplateRoot = sdoc_template_root
        self.sdocTemplateId = sdoc_template_id
        self.sdocSphinx = sdoc_sphinx

    @overload
    def Volume(self):
        """
        return self.volume
        """

    @overload
    def Volume(self, v: str):
        """
        set volume
        return self
        """

    def Volume(self, v: str = None):
        if v is None:
            return self.volume
        else:
            self.volume = os.path.normpath(v).replace("\\", "/")
            return self

    @overload
    def Jservs(self, jservs: dict):
        ...

    @overload
    def Jservs(self) -> str:
        ...

    def Jservs(self, urldict: dict = None):
        '''
        :param urldict:
            E.g. {x: 'http://127.0.0.1:8964/jserv-album'}
        :return: self when setting, jservs lines, [['x', 'http://127.0.0.1:8964/jserv-album']], when getting.
        '''
        if urldict is None:
            return [[k, self.jservs[k]] for k in self.jservs]
        else:
            self.jservs = {**self.jservs, **urldict}
            self.jserv_utc = datetime.now(tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
            return self

    def jservLines(self, peers_define: List[Synode]):
        return '' if peers_define is None else \
                [':\t'.join([p.synid, self.jservs[p.synid] if \
                p.synid in self.jservs else \
                "http://?:?/{}".format(JProtocol.urlroot)]
            ) for p in peers_define]

    def acceptj_butme(self, myid: str, peers: List[Synode]):
        if peers is not None:
            for p in peers:
                if myid != p.synid and not LangExt.isblank(p.jserv):
                    self.jservs[p.synid] = p.jserv
