import io
import unittest

from inventory import scan


class TestInventory(unittest.TestCase):
    def test_global_dedup_conflict_and_mixed_labels(self):
        data = (b'2013-03-01,01:02:03,Door,ON,Sleep="begin"\n'
                b'2013-03-01,02:03:04,Door,OFF,Sleep\n'
                b'2013-03-01,01:02:03.000000,Door,ON,Other_Activity\n'
                b'2013-03-01,03:04:05,Door,ON,Sleep="end"\n')
        result,labels = scan(io.BytesIO(data), True)
        self.assertEqual(result["events_kept"],3)
        self.assertEqual(result["duplicates_with_different_annotation"],1)
        self.assertEqual(result["unmatched_begin"]+result["unmatched_end"],0)
        self.assertEqual(labels["Sleep"],dict(begin=1,plain=1,end=1))
        self.assertNotIn("Other_Activity",labels)

    def test_marker_accounting_and_complete_outage_day(self):
        data = (b"2010-11-01 12:00:00 M001 ON Sleeping end\n"
                b"2010-11-01 13:00:00 M001 OFF Sleeping begin\n"
                b"2010-11-03 12:00:00 M001 ON Sleeping begin\n"
                b"2010-11-03 13:00:00 M001 OFF\n")
        result,labels = scan(io.BytesIO(data),False)
        self.assertEqual((result["unmatched_begin"],result["unmatched_end"]),(2,1))
        self.assertEqual((result["sensor_gaps_at_least_24h"],result["offline_gap_days"]),(1,1))
        self.assertEqual(result["sensor_unavailable_days"],1)
        self.assertEqual(labels[""]["none"],1)
