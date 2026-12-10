
from dataclasses import dataclass
from typing import List
from anson.io.odysz.anson import Anson

@dataclass
class CentralSettings(Anson): 
    market: str   # "my""
    vol_name: str # "VOLUME_HOME
    volume: str   # "../regist-vol
    port: str     # 1990"
    conn: str     # "sys-sqlite
    startHandler: List #: []"
    rootkey: str  # "0123456789ABCDEF"
    
    def __init__(self):
        super().__init__()
        self.market = None
        self.vol_name = None
        self.volume = None
        self.port = None
        self.conn = None
        self.startHandler = None
        self.rootkey = None
