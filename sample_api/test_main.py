import unittest
from sample_api.main import timeNow

class testPackage(unittest.TestCase):
    def test_timeNow(self):
        assert type(timeNow()) == str