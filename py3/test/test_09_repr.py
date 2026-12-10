import unittest
from dataclasses import dataclass
from typing import cast

from anson.io.odysz.anson import Anson


@dataclass
class T_SynOrg(Anson):
    parent: str
    orgId: str

    def __init__(self):
        super().__init__()
        self.parent = cast(str, None)


@dataclass
class T_OrgHolder(Anson):
    org: T_SynOrg

    def __init__(self):
        super().__init__()
        self.org = cast(T_SynOrg, None)


@dataclass
class T_OwnRepr(Anson):
    x: int

    def __init__(self):
        super().__init__()

    def __repr__(self):
        return 'own'


class ReprTest(unittest.TestCase):
    def testUnsetFields(self):
        h = T_OrgHolder()
        h.org = T_SynOrg()
        h.org.orgId = 'o1'

        s = repr(h)  # used to raise AttributeError: no attribute 'parent'
        self.assertIn(", parent=None,", s)
        self.assertIn("orgId='o1'", s)
        self.assertEqual(s, str(h))

        # requires anson.py3 0.6.15
        self.assertFalse(hasattr(h.org, 'parent'))
        self.assertNotIn('parent', h.toBlock())

    def testSubclassRepr(self):
        self.assertEqual('own', repr(T_OwnRepr()))

    def testCycle(self):
        h = T_OrgHolder()
        h.org = h
        self.assertIn('org=...', repr(h))


if __name__ == '__main__':
    unittest.main()
