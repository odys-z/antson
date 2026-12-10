from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Tuple, Union
from urllib.parse import urlparse
import re

from anson.io.odysz.common import LangExt, Utils
from anson.io.odysz.utils import Regexs

from anson.io.odysz.anson import JsonOpt, Anson


class MsgCode(Enum):
    """
    public enum MsgCode {ok, exSession, exSemantic, exIo, exTransct, exDA, exGeneral, ext };
    """
    ok = 'ok'
    exSession = 'exSession'
    exSemantics = 'exSemantics'
    exIo = 'exIo'
    exTransc = 'exTransac'
    exDA = 'exDA'
    exGeneral = 'exGeneral'
    ext = 'ext'


class Port(Enum):
    echo = 'echo.less'
    singup = 'signup.less'
    session = 'login.serv'
    r = 'r.serv'


@dataclass
class AnsonHeader(Anson):
    uid: str
    ssid: str
    iv64: str
    usrAct: [str]
    ssToken: str

    def __init__(self, ssid = None, uid = None, token = None):
        super().__init__()
        self.iv64 = None
        self.usrAct = None
        self.ssid = ssid
        self.uid = uid
        self.ssToken = token


@dataclass
class AnsonBody(Anson):
    '''
    The same json structure as io.odysz.semantic.jprotocol.AnsonBody (Java), anson.cmake's
    jprotocol.h and @anclient/semantier's AnsonBody: type, a, uri.
    Fields marked deprecated are not fields of Java AnsonBody, see
    ISSUE anson-body-fields, semantic-jserv/issues/anson-body-fields.md.
    '''
    uri: str
    parent: Optional['AnsonMsg']
    '''
    @deprecated since 0.6.17, ISSUE anson-body-fields: planned to be removed (ignored by Java, not in cpp).
    '''
    a: str
    rs: dict
    '''
    @deprecated since 0.6.17, ISSUE anson-body-fields: a field of Java AnsonResp, not AnsonBody.
    '''
    m: str
    '''
    @deprecated since 0.6.17, ISSUE anson-body-fields: a field of Java AnsonResp, not AnsonBody.
    '''
    map: dict
    '''
    @deprecated since 0.6.17, ISSUE anson-body-fields: a field of Java AnsonResp, not AnsonBody.
    '''
    opts: JsonOpt
    '''
    @deprecated since 0.6.17, ISSUE anson-body-fields: a field of Java AnsonMsg, not AnsonBody.
    '''
    addr: str
    '''
    @deprecated since 0.6.17, ISSUE anson-body-fields: a field of Java AnsonMsg, not AnsonBody.
    '''
    version: str
    '''
    @deprecated since 0.6.17, ISSUE anson-body-fields: a field of Java AnsonMsg, not AnsonBody.
    '''
    seq: int
    '''
    @deprecated since 0.6.17, ISSUE anson-body-fields: a field of Java AnsonMsg, not AnsonBody.
    '''


    def __init__(self, parent = None):
        super().__init__()
        self.a = None
        self.rs = None
        self.m = None
        self.map = None
        self.opts = None
        self.addr = None
        self.version = None
        self.seq = None
        self.uri = None
        self.parent = parent

    def A(self, a: str) -> 'AnsonBody':
        self.a = a
        return self

    def Uri(self, func_uri):
        self.uri = func_uri
        return self

@dataclass
class AnsonMsg(Anson):
    body: List[AnsonBody]
    header: AnsonHeader

    port: Optional[Port]
    '''
    The semantic-serv port, optional only when deserializing by Anson.fromJson().
    '''

    code: MsgCode
    opts: JsonOpt
    addr: str
    seq: int
    version: str

    def __init__(self, p: Enum = None):
        super().__init__()
        self.header = None
        self.code = None
        self.opts = None
        self.addr = None
        self.seq = None
        self.version = None
        self.port = p
        self.body: List[AnsonBody] = []

    def Header(self, h: AnsonHeader = None, ssinf: 'SessionInf' = None) -> 'AnsonMsg':
        if h is not None:
            self.header = h
        if ssinf is not None:
            self.header = AnsonHeader()
            self.header.uid = ssinf.uid
            self.header.ssid = ssinf.ssid
            self.header.ssToken = ssinf.ssToken
        return self

    def Body(self, bodyItem: Optional[AnsonBody]=None) -> Union['AnsonMsg', AnsonBody, None]:
        if bodyItem is None:
            return None if LangExt.len(self.body) == 0 else self.body[0]
        else:
            self.body.append(bodyItem)
            return self


Anson.enclosinguardtypes.add(AnsonMsg)


@dataclass
class UserReq(AnsonBody):
    
    def __init__(self):
        super().__init__()
        self.a = None


@dataclass
class AnsonResp(AnsonBody):
    code: MsgCode
    parent: str

    def __init__(self):
        super().__init__()
        self.a = None
        self.code = MsgCode.ok

    def msg(self) -> str:
        return self.m
    
    def Code(self, code: MsgCode):
        self.code = code
        return self


class OnError:
    """
    Java io.odysz.semantic.jprotocol.JProtocol.OnError, err(MsgCode code, String msg, String ... args).
    Moved from anclient.py3 jclient.py since semantics.py3 0.6.18.
    """
    err : Callable = None
    def __call__(self, code: MsgCode, msg: str, *args: str) -> None:
        return self.err(code, msg, args)

    def __init__(self, on_err: Callable[[MsgCode, str, ...], None]):
        self.err = on_err


class JProtocol:
    OnError = OnError

    urlroot: str = 'must call JProtocol.setup()'
    '''
    @deprecated
    replaced by protocolpath
    '''

    protocolpath: str

    @staticmethod
    def setup(urlpath: str, p: Port = None):
        '''
        @deprecated

        static usage of JProtocol is deprecated
        '''
        JProtocol.urlroot = urlpath
        # And understand p ?
    
    def __init__(self, protocol_id: str = ''):
        self.protocolpath = protocol_id

@dataclass
class JServUrl(Anson):
    https: bool
    ip: str
    port: int
    subpaths: List[str]
    jservtime: str


    jprotocol: JProtocol = field(metadata={'ignore': True})
    '''
    @since 0.5.7
    '''

    def __init__(self,
                 jservurl: str = None,
                 https: bool=False,
                 ip: str=None, port: Optional[int]=80, iport: Optional[Union[str, Tuple[str, int]]] = None,
                 protocolroot: str = '',
                 jprotocol: JProtocol = None,
                 subpaths: Optional[List[str]]=None):
        super().__init__()

        if jprotocol is None:
            self.jprotocol = JProtocol(protocol_id=protocolroot)
        else:
            self.jprotocol = JProtocol(jprotocol.protocolpath)
        
        self.https = https
        self.ip = ip
        self.port = port
        if iport is not None:
            if isinstance(iport, tuple):
                self.ip = iport[0]
                self.port = iport[1]
            else:
                host_port = iport.split(":")
                self.ip = host_port[0]
                self.port = int(host_port[1])
        self.subpaths = subpaths or []
        self.jservtime = '1911-10-10'

        # subpaths: the path after the protocol root, which is jprotocol's, never repeated here
        if jservurl:
            parts = Regexs.get_http_parts(jservurl)
            if parts is None:
                raise ValueError(f'Not a jserv url: {jservurl}')
            self.https = parts[1]
            self.ip = parts[2]
            self.port = parts[3]
            # The url's first segment is its root, never kept in subpaths, as in Java's
            # JServUrl.jserv(url, timestamp): a protocol given is the root, otherwise the url's.
            paths = [p for p in (parts[4] or []) if not LangExt.isblank(p)]
            if len(paths) > 0:
                if jprotocol is None and LangExt.isblank(protocolroot):
                    self.jprotocol = JProtocol(protocol_id=paths[0])
                elif paths[0] != self.jprotocol.protocolpath:
                    Utils.warn('JServUrl: the root of {}, {}, is not the protocol\'s, {}.',
                               jservurl, paths[0], self.jprotocol.protocolpath)
            self.subpaths = paths[1:]

    def __str__(self):
        scheme = "https" if self.https else "http"
        raw_paths = [self.jprotocol.protocolpath, *self.subpaths]
        path = "/".join(v for v in raw_paths if not LangExt.isblank(v))
        return f"{scheme}://{self.ip}:{self.port}/{path}"

    def jserv(self):
        return self.__str__()

    @staticmethod
    def asJserv(jserv: str):
        parts = urlparse(jserv)
        https = parts.scheme == 'https'
        paths = [p for p in parts.path.split('/') if not LangExt.isblank(p)]
        return JServUrl(https=https,
                        ip=parts.hostname, port=parts.port or (443 if https else 80),
                        protocolroot=paths[0] if len(paths) > 0 else '',
                        subpaths=paths[1:])
    
    @staticmethod
    def valid(jserv: str, rootpath: str = None):
        '''
        @deprecated
        There are better version in anson.cmake
        :param jserv:
        :param rootpath: length template, not really used
        '''
        if rootpath is None:
            rootpath = JProtocol.urlroot

        if LangExt.len(jserv) < 8 + len(rootpath):
            return False

        try:
            parts = urlparse(jserv)
            # raises ValueError for a non-numeric or out-of-range port, e.g. http://127.0.0.1:dddd/...
            port = parts.port
        except ValueError:
            return False

        urlroot = re.sub('^/*', '', parts.path.removeprefix("/")) if LangExt.len(parts.path) > 0 else ''
        return (port is None or port >= 1024) \
            and (parts.scheme == "http" or parts.scheme == "https") \
            and rootpath == urlroot.split('/')[0]

    def is_valid(self, target_jserv: str):
        '''
        @seince 0.5.8
        :param targe_jserv:
        :return: True valid agains my jprotocol.
        '''
        return JServUrl.valid(target_jserv, self.jprotocol.protocolpath)
