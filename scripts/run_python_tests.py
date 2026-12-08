import glob
import importlib.util
import os
import sys
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT_DIR, 'src'))
sys.path.insert(0, os.path.join(ROOT_DIR, 'packages', 'hachi', 'src'))
sys.path.insert(0, ROOT_DIR)

files = sorted(glob.glob(os.path.join(ROOT_DIR, 'tests', 'test_*.py')))
total = 0
for f in files:
    spec = importlib.util.spec_from_file_location('m', f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for k, fn in sorted(vars(m).items()):
        if k.startswith('test_') and callable(fn):
            fn()
            total += 1
        elif isinstance(fn, type) and issubclass(fn, unittest.TestCase) and fn is not unittest.TestCase:
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(fn)
            res = unittest.TextTestRunner(verbosity=0).run(suite)
            assert res.wasSuccessful(), f'Failed in {f}'
            total += res.testsRun
print(f'Executed {total} unit tests across {len(files)} suites')
