import unittest
from ln_runs import runs


class RunsTest(unittest.TestCase):
    def test_ignores_releases_and_intervening_notes(self):
        notes = [(i * 12, 3, 6 * (i % 2)) for i in range(6)]
        notes += [(6, 3, 0), (18, 1, 0)]
        self.assertEqual(runs(reversed(notes)), [(0, 60, 3, 6)])

    def test_gap_splits_and_short_runs_are_dropped(self):
        notes = [(t, 0, 0) for t in (0, 12, 24, 48, 60)]
        self.assertEqual(runs(notes, minimum=3), [(0, 24, 0, 3)])

    def test_rejects_bad_arguments(self):
        for kwargs in ({"step": 0}, {"minimum": 0}, {"notes": [(0, -1, 0)]}):
            with self.subTest(kwargs), self.assertRaises(ValueError):
                runs(**{"notes": [], **kwargs})
        with self.assertRaises(TypeError):
            runs([(0.5, 0, 0)])
