"""
    debug/run as script
    working folder: semantics.py3
"""

import os
import sys
import unittest

from anson.io.odysz.common import Utils

# the working copy, not an installed semanticshare: before any test imports it
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

def run_script(script_path):
    python = 'py' if Utils.iswindows() else 'python3'
    os.system(f'{python} {script_path}')

test_loader = unittest.TestLoader()
test_suite = test_loader.discover(start_dir='test', pattern='t_*.py')


if __name__ == '__main__':
    unittest.TextTestRunner(verbosity=2).run(test_suite)
    print('OK: Semantics.py3/test.test')
