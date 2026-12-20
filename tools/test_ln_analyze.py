"""ln_analyze.py のテスト: python tools/test_ln_analyze.py"""
import struct
import tempfile
import unittest
from pathlib import Path

import ln_analyze as la


def s(text: str) -> bytes:
    raw = text.encode()
    return b"\x0b" + bytes([len(raw)]) + raw if raw else b"\x00"


def osu(cs="7", mode="3", od="8", objects="") -> bytes:
    return (f"osu file format v14\n\n[General]\nMode: {mode}\n\n[Difficulty]\nCircleSize:{cs}\n"
            f"OverallDifficulty:{od}\n\n[HitObjects]\n{objects}").encode()


class Labels(unittest.TestCase):
    def test_same_as_nakurutool(self):  # Analyze7kTests.cs と同じ期待値
        for raw, label in ((9, "9th Dan Mid"), (9.2, "9th Dan Mid/High"), (13.4, "Zenith Dan High"),
                           (13.6, "Stellium Dan Low"), (11.4, "Gamma Dan High"), (1, "1st Dan Mid"),
                           (10, "10th Dan Mid"), (-0.5, "0th Dan Low"), (14.5, "Stellium Dan High")):
            self.assertEqual(la.dan_label(raw), label)

    def test_ln_genres(self):
        def dan(ratio):
            return {"bucketFeatures": {"version": 1, "lnRatio": ratio, "patterns": [
                {"id": "lninverse", "score": 0.7}, {"id": "lnrelease", "score": 0.4}, {"id": "ln", "score": 0.55}]}}
        self.assertEqual(la.ln_genres(dan(0.5)), ["General", "Inverse"])
        self.assertEqual(la.ln_genres(dan(0.3)), [])
        self.assertEqual(la.ln_genres({}), [])


class Header(unittest.TestCase):
    def test_circle_size(self):
        for cs, good in (("7", 1), ("7.021", 1), ("7.49", 1), ("6.5", 0), ("7.5", 0), ("NaN", 0), ("4", 0)):
            if good:
                self.assertEqual(la.parse_header(osu(cs))[0], 8)
            else:
                with self.assertRaises(la.AnalyzeError) as e:
                    la.parse_header(osu(cs))
                self.assertEqual(e.exception.reason, "not_7k")

    def test_leading_blank_and_invalid(self):
        self.assertEqual(la.parse_header(b"\xef\xbb\xbf\r\n " + osu())[0], 8)
        for raw in (b"not an osu file", osu(od="11"), osu(od="nan")):
            with self.assertRaises(la.AnalyzeError) as e:
                la.parse_header(raw)
            self.assertEqual(e.exception.reason, "invalid_file")


class Stats(unittest.TestCase):
    def test_notes(self):
        lines = la.parse_header(osu(objects="36,192,0,128,0,100:0:0:0:0:\n475,192,50,1,0,0:0:0:0:\n"
                                            "36,192,NaN,1,0\n109,192,60,128,0,60:0:0:0:0:\n"))[2]
        self.assertEqual(la.parse_notes(lines), [(0, 100, 0), (50, None, 6), (60, None, 1)])

    def test_overlap(self):
        # 列0: 0-1000、列1: 500-1500、列2: 1000 の単ノーツ、列0: 1200 の単ノーツ
        x = la.ln_stats([(0, 1000, 0), (500, 1500, 1), (1000, None, 2), (1200, None, 0)])
        self.assertEqual((x["note_count"], x["ln_count"], x["ln_ratio"]), (4, 2, 0.5))
        self.assertEqual((x["ln_ms_median"], x["hold_concurrency_max"]), (1000, 2))
        self.assertEqual(x["hold_concurrency_avg"], 1.3333)
        self.assertEqual(x["hold_time_share_ge2"], 0.3333)
        self.assertEqual(x["release_while_holding_share"], 0.5)
        self.assertEqual(x["release_head_sync_share"], 0.5)
        self.assertEqual(x["release_head_near_share"], 0)
        self.assertEqual(x["head_during_hold_share"], 0.75)
        self.assertEqual(x["same_column_regrip_ms_median"], 200)
        self.assertEqual((x["nps_peak_1s"], x["releases_peak_1s"], x["actions_peak_1s"]), (3, 2, 4))

    def test_empty_and_rice(self):
        self.assertIsNone(la.ln_stats([])["ln_ratio"])
        self.assertIsNone(la.ln_stats([(0, None, 0)])["ln_ms_median"])


class Databases(unittest.TestCase):
    def test_round_trip(self):
        md5 = "a" * 32

        def beatmap(h):
            stars = struct.pack("<i", 0) * 3 + struct.pack("<iBiBf", 1, 8, 0, 12, 4.5)
            return (b"".join(map(s, ["Ar", "", "Ti", "", "Cr", "Ver", "a.mp3", h, "x.osu"])) + bytes(15 + 16 + 8) + stars
                    + bytes(12) + struct.pack("<i", 2) + bytes(34) + struct.pack("<ii", 11, 22) + bytes(15)
                    + s("src") + s("") + bytes(2) + s("") + bytes(10) + s("22 dir") + bytes(18))

        with tempfile.TemporaryDirectory() as d:
            db, col = Path(d, "osu!.db"), Path(d, "collection.db")
            db.write_bytes(struct.pack("<iiBq", 20250101, 1, 1, 0) + s("p") + struct.pack("<i", 2)
                           + beatmap("b" * 32) + beatmap(md5))
            col.write_bytes(struct.pack("<ii", 20250101, 1) + s("LN") + struct.pack("<i", 1) + s(md5))
            self.assertEqual(la.read_collections(col), {"LN": [md5]})
            found = la.read_osu_db(db, {md5})
        self.assertEqual(list(found), [md5])
        self.assertEqual(found[md5]["folder"], "22 dir")
        self.assertEqual((found[md5]["file"], found[md5]["beatmap_id"], found[md5]["star_rating"]), ("x.osu", 11, 4.5))


if __name__ == "__main__":
    unittest.main()
