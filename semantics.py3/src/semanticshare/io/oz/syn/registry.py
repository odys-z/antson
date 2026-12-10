from dataclasses import dataclass
from enum import Enum
from typing import List, Union, cast, Optional

from anson.io.odysz.anson import Anson
from anson.io.odysz.common import LangExt
from semanticshare.io.odysz.semantic.jprotocol import AnsonBody, AnsonMsg, AnsonResp, JServUrl, JProtocol

from . import Synode, SyncUser, SynodeMode


@dataclass
class SynOrg(Anson):
    meta: str

    orgId: str
    orgName: str
    # edu | org | com | ...
    orgType: str
    ''' This is a tree table. '''
    parent: Optional[AnsonMsg]

    fullpath: str
    """
    Ignored by toJson / toBlock in java
    """

    webroot: str
    ''' web server url, configured in dictionary like: $WEB-ROOT:8888 '''
    homepage: str
    ''' The home page url (landing page) '''
    album0: str
    ''' The default resources collection, usually a group / tree of documents.'''

    def __init__(self, orgtype:str='', orgid:str='', orgname:str='', webroot:str='', homepage:str='', albumid=''):
        super().__init__()
        self.meta = None
        self.parent = None
        self.fullpath = ""
        self.orgId = orgid
        self.orgName = orgname
        self.orgType = orgtype
        self.webroot = webroot
        self.homepage = homepage
        self.album0 = albumid


@dataclass
class SynodeConfig(Anson):
    debug: bool
    '''
    Java but not used
    '''
    chsize: int
    '''
    Java but not used
    '''

    sysconn: str
    synconn: str

    synid: str
    domain: str
    mode: Union[str, None]
    admin: str
    org: SynOrg
    ''' Market, organization or so? '''
    syncIns: float
    '''
     * Synchronization interval, initially, in seconds.
     * No worker thread started if less or equals 0.
    '''

    peers: List[Synode]

    https: bool

    def __init__(self, domain:str=None, synode:str=None,
                 synconn:str=None, sysconn:str=None, admin:str='admin',
                 org:SynOrg=None, peers:List=None, mode:str=None):
        super().__init__()
        self.debug = None
        self.chsize = None
        self.syncIns = None
        self.synconn = synconn
        self.sysconn = sysconn
        self.domain  = domain
        self.org   = org
        self.https = False
        self.synid = synode
        self.admin = admin
        self.peers = peers
        self.mode  = mode

    def overlay(self, by):
        ''' self.org |= by.org '''
        self.chsize  = by.chsize if by.chsize >= 0 else self.chsize
        self.synconn = by.synconn if not LangExt.isblank(by.synconn) else self.synconn
        self.sysconn = by.sysconn if not LangExt.isblank(by.sysconn) else self.sysconn
        self.domain  = by.domain if not LangExt.isblank(by.domain) else self.domain
        self.org   = by.org if not LangExt.isblank(by.org) else self.org
        self.https = by.https if by.https is not None else self.https
        self.synid = by.synid if not LangExt.isblank(by.synid) else self.synid
        self.admin = by.admin if not LangExt.isblank(by.admin) else self.admin
        self.mode  = by.mode if not LangExt.isblank(by.mode) else self.mode

        def find_mypeer(pid: str) -> Synode:
            if LangExt.len(self.peers) > 0:
                for p in self.peers:
                    if p.synid == pid:
                        return p
            return None

        self.peers = by.peers; # always trust reply
        if LangExt.len(by.peers) > 0:
            for p in by.peers:
                p.domain = self.domain

    def set_domain(self, domid: str):
        self.domain = domid
        if LangExt.len(self.peers) > 0:
            for p in self.peers:
                p.domain = domid

    def set_org(self, orgid: str, orgtype: str, orgname: str = None):
        self.org.orgId = orgid
        self.org.orgType = orgtype
        self.org.orgName = orgname if orgname is not None else f'{orgid}-{orgtype}'
        if LangExt.len(self.peers) > 0:
            for p in self.peers:
                p.org = orgid

@dataclass
class AnRegistry(Anson):
    json: str
    '''
    Null java equivolent
    '''
    config: SynodeConfig
    synusers: List[SyncUser]

    def __init__(self):
        super().__init__()
        self.json = None
        self.config = cast('SynodeConfig', None)
        self.synusers = []
        # self.json = cast(str, None)

    @staticmethod
    def load(path: str) -> 'AnRegistry':
        return cast('AnRegistry', Anson.from_file(path))
        
    def find_peer(self, peerid: str):
        return None if LangExt.isblank(peerid) or self.config.peers is None \
            else AnRegistry.find_synode(self.config.peers, peerid) \
    
    @classmethod
    def find_synode(cls, synodes: List[Synode], id):
        if synodes is not None:
            for peer in synodes:
                if peer.synid == id:
                    return peer
        return None

    @classmethod
    def find_synuser(cls, users: List[SyncUser], id):
        if users is not None:
            for u in users:
                if u.userId == id:
                    return u
        return None

    def find_hubpeer(self):
        if LangExt.len(self.config.peers) > 0:
            for p in self.config.peers:
                if p.remarks == SynodeMode.hub.name:
                    return p
            else:
                p0 = self.config.peers[0]
                return p0 if LangExt.isblank(p0.stat) and LangExt.isblank(p0.remarks) else None
        return None


@dataclass
class Centralport(Enum):
    heartbeat:str = "ping.serv"
    session  :str = "login.serv"
    regist   :str = "regist.serv"
    menu     :str = "menu.serv"
    community:str = "community.serv"
    domx     :str = "domx.serv"
    admin    :str = "admin.serv"
    signup   :str = "signup.serv"
    '''
    Since 0.1.9 (the central), signing up a new user, without a session, see SignupReq / SignupResp.
    '''


@dataclass
class CynodeStats:
    create :str = "c"
    asHub  :str = "h"
    asPeer :str = "p"
    die    :str = "d"


@dataclass
class RegistReq(AnsonBody):
    
    class A:
        createOrg      = "c/org"
        queryDomx      = "r/domx"
        queryDomConfig = "r/dom-config"
        registDom      = "c/domx"
        updateDom      = "u/domx"
        submitSettings = "u/settings"

    market: str
    diction: Optional[SynodeConfig]
    myjserv: Optional[JServUrl]
    myProtocolPath: Optional[str]
    '''
    Note: for the submitting jserv's, not for the request itself.
    '''
    mystate: Optional[str]

    def __init__(self, act: str=None, market:str=None):
        super().__init__()
        self.myjserv = None
        self.myProtocolPath = None
        self.market = market
        self.a = act
        self.diction = None

    def dictionary(self, d: SynodeConfig):
        self.diction = d
        return self
    
    def domain(self):
        return None if self.diction is None else \
               self.diction.domain

    def Jservtime(self, utc:str):
        if self.myjserv is None:
            self.myjserv = JServUrl()
        self.myjserv.jservtime = utc
        return self

    def jserurl(self, https: bool, iport: tuple[str, int], jprotcl:JProtocol):
        '''
        @deprecated
        :param https:
        :param iport:
        :return:
        '''
        self.myjserv = JServUrl(
            https=https, ip=iport[0],
            jprotocol=jprotcl,
            port=iport[1])
            # 2025-09-29 Java version doesn't have this line:
            # subpaths=[JProtocol.urlroot],
        self.my_protocolpath(jprotcl.protocolpath)
        return self

    def as_jserv(self, jserv: str):
        self.myjserv = JServUrl.asJserv(jserv)

    def mystate(self, stat: CynodeStats=None):
        self.mystate = stat
        return self

    def my_protocolpath(self, protcl_pth):
        self.myProtocolPath = protcl_pth
        return self


@dataclass
class RegistResp(AnsonResp):
    class R:
        ok = "ok"
        domexists = "domexists"
        invalid = "invalid"
        error = "error"

    r: str
    orgDomains: List[str]
    
    diction: SynodeConfig
    
    def __init__(self):
        super().__init__()
        self.r = ''
        self.orgDomains = []
        self.diction = SynodeConfig()
    
    def next_installing(self):
        for p in self.diction.peers:
            if p is not None and p.stat == CynodeStats.create:
                return p.synid
        return None

    def domains(self):
        return self.orgDomains if self.orgDomains is not None else []


@dataclass
class SignupReq(AnsonBody):
    """
    Java io.oz.syn.registry.SignupReq, request of the central's sign-up tier (signup.serv,
    Centralport.signup), the only port serving users without a session. The same as registry.ts'.

    A new user signs up as a domain admin, role r01, of a new community, or joins an existing
    community of the central's market. The password is sent as is, so the central must be served over https.

    TODO move to AnSession's package for all languages, with SignupResp (reminded).
    @since semantics.py3 0.6.18
    """
    class A:
        signup  = "c/user"
        '''
        Sign up a user, into a new community (newOrg) or an existing one.
        '''
        market  = "r/market"
        '''
        The central's market, id and name (SignupResp.market, marketName).
        '''
        qryOrgs = "r/orgs"
        '''
        Communities of the market for users to join, replied in SignupResp.rs: orgId, orgName.
        '''

    class Condts:
        '''
        Names of the conditions in pageInf.
        '''
        orgName = "orgName"

    uid: Optional[str]
    userName: Optional[str]
    pswd: Optional[str]
    '''
    Plain text, only sent by signing up.
    '''
    orgId: Optional[str]
    '''
    The community, a new one's if newOrg, otherwise an existing one to join.
    '''
    newOrg: bool
    orgName: Optional[str]
    pageInf: Optional[Anson]
    '''
    A.qryOrgs: Java io.odysz.transact.sql.PageInf, with condition Condts.orgName.
    Not yet ported to py3; leave it None for all the communities of the market.
    '''

    def __init__(self, act: str = None, uri: str = None):
        super().__init__()
        self.a = act
        self.uri = uri
        self.uid = None
        self.userName = None
        self.pswd = None
        self.orgId = None
        self.newOrg = False
        self.orgName = None
        self.pageInf = None


@dataclass
class SignupResp(AnsonResp):
    """
    Java io.oz.syn.registry.SignupResp, reply of the central's sign-up tier.
    @since semantics.py3 0.6.18
    """
    uid: Optional[str]
    orgId: Optional[str]
    '''
    The user's community.
    '''
    market: Optional[str]
    marketName: Optional[str]

    def __init__(self):
        super().__init__()
        self.uid = None
        self.orgId = None
        self.market = None
        self.marketName = None


def loadYellowPages():
    path = ""
    registry = AnRegistry().load(path)
    return registry
