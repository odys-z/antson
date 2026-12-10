'''
    Install T06B:
    cd test/T06B
    python -m build
    pip install dist/T06B-...whl
    [Optional in pycharm], File → Invalidate Caches → Invalidate and Restart.
    [Optional in pycharm], mark test/T06B-pyprj/src as test source root]
'''
from anson.io.odysz.anson import Anson


class T06B (Anson):
    f_b: str

    def __init__ (self):
        Anson.__init__ (self)
