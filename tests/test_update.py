import unittest, datetime, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from update_data import duration, transform, load_previous
class TestUpdate(unittest.TestCase):
    def test_duration(self):
        self.assertEqual(duration("P1DT2H3M4S"),93784)
        self.assertEqual(duration("P0D"),0)
        self.assertEqual(duration("PT1H"),3600)
        with self.assertRaises(ValueError):duration("not a time")
    def test_transform(self):
        now=datetime.datetime(2027,1,1,tzinfo=datetime.timezone.utc)
        raw=[{"id":1,"name":"Test active","nationality":[{"name":"China"}],"type":{"name":"Government"},"time_in_space":"P20D","eva_time":"PT3H","status":{"name":"Active"},"in_space":True,"last_flight":"2026-12-25T00:00:00Z","flights_count":2,"spacewalks_count":1}]
        s=transform(raw,load_previous(),now)
        self.assertEqual(len(s["current"]),1)
        self.assertEqual(s["astronauts"][0]["seconds"],1728000)
        self.assertNotIn("eva",s)
        self.assertEqual(s["current"][0]["start"],"2026-12-25T00:00:00Z")
        raw[0]["time_in_space"]="P9999D"
        with self.assertRaises(ValueError):transform(raw,load_previous(),now)
if __name__=="__main__":unittest.main()
