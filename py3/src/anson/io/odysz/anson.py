import sys

from anson.io.odysz.common import Utils

sys.stdout.reconfigure(encoding="utf-8")

from dataclasses import dataclass, Field, field
from pathlib import Path

import json
import reprlib
from enum import Enum
from importlib.util import find_spec
from numbers import Number
from typing import Union, Optional, List, cast

from typing_extensions import get_args, get_origin

java_src_path: str = 'semanticshare'
java_src_paths: List[str] = ['semanticshare']

def class4Name(m, clssn: str) -> type:
    """
    With returned class type:
        obj = cls()  # Adjust arguments as needed
        obj.__type__=f'{m}.{clssn}'
    :param m:
    :param clssn:
    :return class type:
    """

    def has_module(name: str):
        try:
            return find_spec(name) is not None
        except Exception as exp:
            if Anson.verbose: print(name, exp)
        return False

    def adjustMoudlename(m: str):
        if len(m) == 0:
            for pkg in java_src_paths:
                if has_module(pkg):
                    return pkg
            return ''

        if has_module(m):
            return m

        for pkg in java_src_paths:
            candidate = f'{pkg}.{m}'
            if has_module(candidate):
                return candidate

    module = __import__(adjustMoudlename(m), fromlist=[clssn])
    cls = getattr(module, clssn)
    cls.__type__=f'{m}.{clssn}'
    return cls

def getClass(_typ_: Optional[str]):
    if _typ_ is None:
        return None
    parts = _typ_.split('.')
    module = ".".join(parts[:-1])
    # m = __import__(module if module is not None else '__main__')
    # for comp in parts[1:]:
    #     m = getattr(m, comp)
    # return m
    return class4Name(module, parts[-1])

def AnsonField(value):
    def decorator(func):
        func.metadata = value
        return func # unchanged, just tagged
    return decorator

class AnsonFieldMeta:
    metadata: Optional[dict]
    dataAnclass: Optional[str]
    fieldname: str

    def __init__(self, **kwargs):
        self.elemtype = kwargs.get('elemtype', None)
        antype = kwargs.get('type', None)
        self.dataAnclass = kwargs.get('dataAnclass')
        self.metadata = kwargs.get('metadata')
        self.antype = type(self.dataAnclass)
        self.antype = antype if not isinstance(antype, str) else getClass(antype)

    def isAnson(self):
        return self.antype is not None and type(self.antype) == type and issubclass(self.antype, Anson)


def _fields(anson):
    """
    Get all fields from an Anson type.
    :param anson: the object of Anson type, for finding its type.
    :param fromval:
    :return:
    """
    _FIELDS = '__dataclass_fields__'
    fds = getattr(type(anson), _FIELDS)
    return {it: AnsonFieldMeta(type=f.type, metadata=f.metadata if hasattr(f, 'metadata') else None) for it, f in fds.items()}


class DataStruct:
    '''
    Should be moved to, or merged with, AnsonAst?
    '''
    def __init__(self, **kwargs):
        self.isEnm = kwargs.get('enum', False)
        self.isLst = kwargs.get('lst', False)
        self.isObj = kwargs.get('obj', False)
        self.isStr = kwargs.get('str', False)
        self.isNum = kwargs.get('num', False)
        self.isBool= kwargs.get('bool', False)
        self.isAnson = kwargs.get('anson', False)
        self.ansoname = kwargs.get('ansontype', f'{__name__}.Anson')


def value_type(v):
    if v is None: return DataStruct()
    t = type(v)
    return DataStruct(anson = issubclass(t, Anson),
                      bool= t==bool,
                      lst = t==list,
                      obj = t==dict or t == object,
                      num = isinstance(v, Number),
                      str=t == str,
                      enum=isinstance(v, Enum),
                      ansontype=f'{t.__module__}.{t.__name__}')


def is_comment(k) -> bool:
    '''
    JSON comments, ignored when deserializing: an object key, or a list element of string,
    starting with "//", e.g. {"//": "a note", "// note 2": ...}, ["// a note", ...].
    '''
    return isinstance(k, str) and k.lstrip().startswith('//')


def strip_comments(v):
    '''
    Remove comments (see is_comment()) from untyped json values, recursively, without other conversion.
    '''
    if isinstance(v, dict):
        return {k: strip_comments(x) for k, x in v.items() if not is_comment(k)}
    if isinstance(v, list):
        return [strip_comments(x) for x in no_comment_items(v)]
    return v


_no_item = object()
'''
Sentinel of an exhausted iterator, as None is a valid list item.
'''


def no_comment_items(lst: list):
    '''
    Iterate a list's items, skipping (with a warning of the string) comment strings, see is_comment().
    A generator, no copy of the list.
    '''
    for x in lst:
        if is_comment(x):
            Utils.warn('Comment string in list dropped: {}', x)
        else:
            yield x


def instanceof(clsname: Union[str, type], props: dict):
    cls = getClass(cast(str, clsname)) if type(clsname) == str else clsname
    try: obj = cls() 
    except Exception as e:
        print('Cannot create instance of', clsname, e)
        raise e
    fds = _fields(obj)
    missingAttrs = []

    if hasattr(props, 'items'):
        for k, v in props.items():
            if is_comment(k):
                continue
            if k != 'type' and k not in fds:
                missingAttrs.append(k)
            setattr(obj, k, Anson.from_value(fds[k].antype if k in fds else None, v))
    else:
        Utils.warn('Unexpected type for dict instance: {}', props)

    if len(missingAttrs) > 0:
        Utils.warn(f'Missing attributes in {obj.__type__ if "__type__" in obj else clsname}: {missingAttrs}. '
                   'Anson expects a __init__() initializing all the none default fields.')

    return obj


def parse_type_(obj) -> Union[str, None]:
    return obj['__type__'] if isinstance(obj, Anson) and hasattr(obj, '__type__') \
        else obj["type"] if isinstance(obj, dict) and 'type' in obj.keys() else None


def parse_forward(ref: Union[type, str]):
    return ref[0] if type(ref) == list else \
        get_args(ref)[0] if get_origin(ref) == list else \
        getClass(cast(str, ref)) if type(ref) == str else \
        ref


class JsonOpt:
    serialize_type: bool
    escape4DB: bool
    doubleFormat: str
    indent: str

    # const map<string, string> astyps;
    astyps: dict[str, str]
    asts: dict[str, 'AnsonAst']

    verbose: bool

    def __init__(self):
        self.verbose = False

        self.astyps = {
            "io.odysz.anson.AnsonAst": "AnsonAst",
            "io.odysz.anson.AnsonJavaEnumAst": "AnsonJavaEnumAst",
            "io.odysz.anson.AnsonBodyAst": "AnsonBodyAst",
            "io.odysz.anson.AnsonMsgAst": "AnsonMsgAst"
        }

        self.asts = {}


@dataclass
class Anson(dict):
    verbose: bool

    enclosinguardtypes = set()
    
    __type__: str
    '''ansons.antson.Anson'''

    comments: str = field(metadata={'ignoreTo': True})

    def __init__(self):
        super().__init__()
        t = type(self)
        self.__type__ = f'{t.__module__}.{t.__name__}'
        self.comments = ''

    def __init_subclass__(cls, **kwargs):
        '''
        Install the safe __repr__() in each subclass before @dataclass processes it.
        @dataclass won't overwrite a __repr__ already in the class's own __dict__,
        so the generated one, which crashes on declared but unassigned fields, is not used.
        A __repr__() written in the subclass body is kept.
        '''
        super().__init_subclass__(**kwargs)
        if '__repr__' not in cls.__dict__:
            cls.__repr__ = Anson.__repr__

    @reprlib.recursive_repr()
    def __repr__(self):
        '''
        Like the dataclass generated __repr__(), but a declared field never assigned
        (no default, not set in __init__() nor by the json) is shown as <unset>, instead of
        raising AttributeError. hasattr() on such a field is still False.
        (issue: printing Anson subclasses with unassigned non-default fields)
        '''
        fds = getattr(type(self), '__dataclass_fields__', {})
        props = ', '.join(
            f'{k}={getattr(self, k)!r}' if hasattr(self, k) else f'{k}=<unset>'
            for k, f in fds.items() if f.repr)
        return f'{type(self).__qualname__}({props})'

    def __setitem__(self, key, value):
        self.__dict__[key] = value

    def __getitem__(self, key):
        return self.__dict__[key]

    @classmethod
    def java_src(cls, src_root: str = 'src'):
        """
        Example
        -------
        To deserialize type: io.oz.syn.AppSettings for Python class src.io.oz.syn.AppSetting
        from synode.py3, call::
        ```python
            Anson.java_src('src')

        :param src_root: e. g. 'src',
        :param requires
        """
        global java_src_path
        java_src_path = src_root

    @classmethod
    def add_package(cls, names: Union[str, List[str]]):
        '''
        Register user pacakges.
        Example
        -------
        ```python
            Anson.add_package('myapp')
            Anson.add_package(['myapp.ext', 'otherlib'])
        ```
        :param names:
        '''
        global java_src_paths
        pkgs = [names] if isinstance(names, str) else list(names)
        for p in reversed(pkgs):
            if p in java_src_paths:
                java_src_paths.remove(p)
            java_src_paths.insert(0, p)
        return cls

    @staticmethod
    def toList_(lst: list, ind: int, beautify):
        # a list in a list, e.g. [["a"], ["b", "c"]], is written the same way (since 0.6.13),
        # not as Python prints it, with single quotes
        return  '[' + ', '.join([e.toBlock_(ind + 0, beautify) if isinstance(e, Anson) \
               else f'"{e}"' if isinstance(e, str) and e is not None \
               else Anson.toList_(e, ind, beautify) if isinstance(e, list) \
               else str(e) for e in lst]) + ']'

    @staticmethod
    def toValue_(v, ind: int, beautify: bool):
        vt = value_type(v)
        return 'null' if v is None \
            else f'"{v}"' if vt.isStr \
            else v.toBlock_(ind + 1, beautify, vt.ansoname) if vt.isAnson \
            else f'"{v.name}"' if vt.isEnm \
            else ('true' if v == True else 'false') if vt.isBool \
            else Anson.toList_(v, ind + 1, beautify) if vt.isLst \
            else Anson.toDict_(v, ind + 1, beautify) if vt.isObj \
            else str(v)

    @staticmethod
    def toDict_(dic: dict, ind: int, beautify):
        nl = '\n'
        return '{}' if len(dic) == 0 else \
            f'{"{" + nl if len(dic) > 1 else "{"}' + ',\n'.join(f'{" " * (ind * 2 + 2) if len(dic) > 1 else ""}' + f'"{k}": ' + Anson.toValue_(dic[k], ind, beautify) for k in dic) + '}' if beautify else \
            '{' + ','.join(f'"{k}": ' + Anson.toValue_(dic[k], ind + 1, beautify) for k in dic) + '}'

    def toBlock(self, beautify=True) -> str:
        '''
        Serialize.
        tip
        ===
        1. It is important to declare all the user classes the subclasses or Anson,
           and with a '@dataclass' annotation.
        2. Fields valued None are not written (no "key": null), and a json null, or a missing
           key, is read back as None, if __init__() initializes all the non-default fields.
           Fields never assigned are printed as <unset> by Anson.__repr__().

        :param beautify: 
        :return: 
        '''
        return self.toBlock_(0, beautify)

    def toFile(self, path: Union[str, Path], newline: str = '\n'):
        '''
        @since 0.6.14 newline
        '''
        with open(path, 'w+', encoding="utf-8", newline=newline) as jf:
            jf.write(self.toBlock(True))

    def save(self, json_path):
        '''
        Save to self.json. There is only on setting.json in a node, and is not movable.
        :return: None
        '''
        self.toFile(json_path)

    def toBlock_(self, ind: int, beautify, suggestype: Optional[type] = None) -> str:
        myfds = _fields(self)
        s = '{\n' if beautify else '{'

        has_prvious = False

        for x, k in enumerate(self.__dict__):
            if '__type__' == k:
                tp = str(self['__type__']).removeprefix(java_src_path+'.')
                if has_prvious: s += ',\n' if beautify else ', '
                s += f'{" " * (ind * 2 + 2) if beautify else ""}"type": "{tp}"'
                has_prvious = True
            else:
                v = self[k]

                if k not in myfds:
                    if k != 'type':
                        Utils.warn("Field {0}.{1} is not defined in Anson or Semantics.py3, which is presenting in data object. Value ignored: {2}.",
                               str(self['__type__']), k, v)
                    continue
                # 2026-8-18 empty ignoring value can handle like this
                fmeta = myfds[k].metadata
                if fmeta and (fmeta.get('ignore') == True or fmeta.get('ignoreTo') == True):
                    continue

                # None (or an unassigned dataclass Field) is not written: no "key": null.
                # Deserializing a missing key, or a json null, leaves / sets the field None.
                if v is None or isinstance(v, Field):
                    continue

                if has_prvious: s += ',\n' if beautify else ','

                s += f'{" " * (ind * 2 + 2)}"{k}": ' if beautify else f'"{k}": '

                s += Anson.toValue_(v, ind, beautify)
                    # else f'"{v}"' if vt.isStr \
                    # else v.toBlock_(ind + 1, beautify, myfds[k].antype) if vt.isAnson \
                    # else f'"{v.name}"' if vt.isEnm \
                    # else Anson.toList_(v, ind + 1, beautify) if vt.isLst \
                    # else Anson.toDict_(v, ind + 1, beautify) if vt.isObj \
                    # else str(v)

                has_prvious = True
        return s + ('\n' if has_prvious and beautify else '') + (' ' * (ind * 2) + '}' if beautify else '}')

    @staticmethod
    def from_value(antype: Union[str, type, None], v):
        if v is None: return None
        vt = value_type(v)

        objtype = parse_type_(v)
        antype = objtype if objtype is not None else antype

        if type(antype) == str:
            try: antype = getClass(antype)
            except: pass

        # return Anson.from_obj(v, anf.antype) if vt.isAnson \
        # return instanceof(antype, v) if vt.isAnson or type(antype) == type and issubclass(antype, Anson) \
        #     else Anson.from_dict(v, antype) if vt.isObj \
        #     else Anson.from_list(v, parse_forward(antype)) if vt.isLst \
        #     else v
        antype = parse_forward(antype)
        return \
            Anson.from_list(v, antype) if vt.isLst else \
            instanceof(antype, v) if vt.isAnson or type(antype) == type and issubclass(antype, Anson) else \
            Anson.from_dict(v, antype) if vt.isObj else \
            v

    @staticmethod
    def from_dict(v: dict, eletype: Union[type, str, None]) -> dict:
        if eletype is None: return strip_comments(v)

        d = {}
        # d, fds = {}, None
        # if eletype is str and issubclass(getClass(eletype), Anson):
        #     d = getClass(eletype)()
        #     fds = _fields(d, None)
        # elif eletype is type and issubclass(eletype, Anson):
        #     d = eletype()
        #     fds = _fields(d, None)

        for k in v:
            if is_comment(k):
                continue
            # d[k] = Anson.from_value(None if fds is None else fds[k].antype, v[k])
            d[k] = Anson.from_value(eletype, v[k])
        return d

    @staticmethod
    def from_list(v: list, eletype: str) -> list:
        # override field type with protocol package's info
        if not isinstance(v, list):
            Utils.warn(f'Expection a list instance, but got "{v}"')
            return [v]

        # one pass, comments skipped; the element type is decided by the first non-comment item
        items = no_comment_items(v)
        first = next(items, _no_item)
        if first is _no_item:
            return []

        _type_ = parse_type_(first)
        eletype = _type_ if _type_ is not None and len(_type_) > 0 else eletype

        lst = [Anson.from_value(eletype, first)]
        lst.extend(Anson.from_value(eletype, x) for x in items)
        return lst

    @staticmethod
    def from_obj(obj: dict, ansontype: Union[str, type]) -> Union['Anson', dict, None]:

        if obj is None: return None

        vt = value_type(obj)

        if vt.isAnson:
            raise TypeError('Not goes alone from_value()?')
            # antype = getClass(ansontype) if vt.ansoname is None else getClass(vt.ansoname)
            # return instanceof(antype, obj)
        elif vt.isObj:
            _t = parse_type_(obj)

            return instanceof(_t, obj) if _t is not None else instanceof(ansontype, obj) if ansontype is not None else obj

            # dicv = {} if _t is None and ansontype is None else getClass(_t)() if _t is not None else getClass(ansontype)()
            # fds = _fields(dicv, obj)
            # # if '__type__' not in fds and type(anson) != dict:
            # #     raise Exception(f'Class {type(anson)} has no field "__type__". Is it a subclass of Anson?')
            #
            # for jsonk in obj:
            #     k = '__type__' if jsonk == 'type' else jsonk
            #     if k != '__type__' and k not in fds:
            #         Utils.warn(f'Field ignored: {k}: {obj[k]}')
            #         continue
            #
            #     dicv[k] = Anson.from_value(fds[k], obj[jsonk])
            # return dicv
        else:
            raise TypeError(f'Not here: {obj}')

    @staticmethod
    def from_json(jsonstr: str, opts: JsonOpt = {}) -> 'Anson':
        obj = json.loads(jsonstr)
        v = Anson.from_envelope(obj)
        if opts and opts.verbose:
            print(v)

        return v

    @staticmethod
    def from_file(fp: Union[str, Path]) -> 'Anson':
        with open(fp, 'r', encoding='utf-8') as file:
            obj = json.load(file)
            an = Anson.from_envelope(obj)
            return an

    @classmethod
    def from_envelope(cls, obj: dict):
        return Anson.from_obj(obj, obj['type'])

Anson.verbose = False

class AnsonException(Exception):
    type = "io.odysz.ansons.x.AnsonException" # 2026.8.20 ISSUE: goes way of IJsonable?
    excode = 0
    err = ""

    def __init__(self, excode: int, template: str, *param: object):
        super().__init__()
        self.excode = excode
        self.err = template if param is None else template.format(param)
