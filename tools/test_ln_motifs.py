"""ln_motifs.py のテスト: python tools/test_ln_motifs.py"""
import unittest

import ln_analyze as la
import ln_motifs as lm


def rows(*masks, step=100, length=None, start=0):
    """列の並びを等間隔の行にする。length があれば LN。"""
    return [(start + i * step, None if length is None else start + i * step + length, c)
            for i, lanes in enumerate(masks) for c in lanes]


class Motifs(unittest.TestCase):
    def check(self, name, notes, hits, eligible, times=None):
        self.assertEqual(lm.counts(notes)[name], (hits, eligible))
        metrics, examples = lm.analyze(notes)
        self.assertAlmostEqual(metrics[name], hits / eligible if eligible else 0.0)
        self.assertEqual(len(examples[name]), hits)
        if times is not None:
            self.assertEqual(examples[name], times)

    def test_converge(self):
        notes = [(0, 400, 0), (100, 401, 1), (200, 399, 2)]  # 終了は ±1 ms のずれ
        self.check("converge2_share", notes, 1, 1, [0])
        self.check("converge3_share", notes, 1, 1, [0])
        self.check("converge3_share", [(0, 400, 0), (0, 400, 1), (200, 400, 2)], 0, 1)
        self.check("converge2_share", [(0, 400, 0), (1, 400, 1)], 0, 1)  # 同時の head
        self.check("converge2_share", [(0, 400, 0), (100, 410, 1)], 0, 0)  # 終了が別

    def test_staged_release(self):
        notes = [(0, 200, 0), (1, 300, 3), (0, 400, 6)]
        self.check("staged_release2_share", notes, 1, 1, [0])
        self.check("staged_release3_share", notes, 1, 1, [0])
        self.check("staged_release2_share", [(0, 200, 0), (0, 202, 1)], 0, 1)
        self.check("staged_release2_share", [(0, 200, 0), (0, 701, 1)], 0, 1)  # 間隔が長すぎる

    def test_step_boundaries(self):
        for gap, hit in ((19, 0), (20, 1), (500, 1), (501, 0)):
            self.check("staged_release2_share", [(0, 100, 0), (0, 100 + gap, 1)], hit, 1)

    def test_anchor_alternation(self):
        alternating = rows([4], [5], [4], [5], start=100)
        self.check("anchor_alternation_share", [(0, 500, 0)] + alternating, 1, 1, [100])
        self.check("anchor_alternation_share", [(0, 400, 0)] + alternating, 0, 0)  # 終了と同時の行は外
        self.check("anchor_alternation_share", [(0, 500, 0)] + rows([4], [5], [4], [6], start=100), 0, 1)
        self.check("anchor_alternation_share", [(0, 500, 0)] + rows([4], [4], [4], [4], start=100), 0, 1)

    def test_exchange_under_hold(self):
        notes = [(0, 1000, 3), (0, 500, 0), (501, 800, 1)]
        self.check("exchange_under_hold_share", notes, 1, 3, [500])
        self.check("exchange_under_hold_share", notes[1:], 0, 2)  # 続くホールドなし
        self.check("exchange_under_hold_share", [(0, 1000, 3), (0, 500, 0), (503, 800, 1)], 0, 3)
        self.check("exchange_under_hold_share", [(0, 1000, 3), (0, 500, 0), (500, 800, 0)], 0, 3)  # 同じ列
        self.check("exchange_under_hold_share", [(0, 1000, 3), (0, 500, 0), (500, None, 1)], 0, 2)  # tap

    def test_staircase(self):
        self.check("staircase_share", rows([0], [1], [2], [3], length=150), 2, 2, [0, 100])
        self.check("staircase_share", rows([6], [4], [3], length=150), 1, 1, [0])
        self.check("staircase_share", rows([0], [1], [0], length=90), 0, 1)
        self.check("staircase_share", rows([0], [3], [4], length=150), 0, 1)  # 3 列飛び
        self.check("staircase_share", rows([0], [1], [2], length=100), 0, 1)  # 重ならない
        self.check("staircase_share", [(0, 400, 0), (100, 400, 1), (200, 400, 2)], 0, 1)  # 終了が進まない

    def test_cross_handoff(self):
        self.check("cross_handoff_share", [(0, 500, 0), (0, 500, 2), (499, 900, 5)], 1, 1, [500])
        self.check("cross_handoff_share", [(0, 500, 6), (500, 900, 1)], 1, 1)
        self.check("cross_handoff_share", [(0, 500, 0), (500, 900, 3)], 0, 1)  # 中央
        self.check("cross_handoff_share", [(0, 500, 0), (500, 900, 1)], 0, 1)  # 同じ側
        self.check("cross_handoff_share", [(0, 500, 0), (0, 900, 1), (500, 900, 5)], 0, 1)  # 離した側に残る

    def test_chords(self):
        a, b = [0, 2, 4, 6], [1, 3, 5]
        notes = rows(a, b, a, b, length=80)
        self.check("chord_alternation_share", notes, 1, 1, [0])
        self.check("complement_swap_share", notes, 3, 3, [0, 100, 200])
        self.check("complement_swap_share", rows([0, 1], [2, 3], length=80), 0, 1)
        self.check("chord_alternation_share", rows([0, 1], [1, 2], [0, 1], [1, 2], length=80), 0, 1)
        self.check("complement_swap_share", rows(a, b), 0, 0)  # LN なし

    def test_rows_do_not_drift(self):
        # 1 ms ずつ続く head を 1 行にまとめない（0,1,2 と 3,4）
        self.assertEqual(lm._Chart([(i, None, i) for i in range(5)]).times, [0, 3])

    def test_malformed(self):
        for notes in ([], [(0, None, 0)], [(0, 100, 0)]):
            metrics, examples = lm.analyze(notes)
            self.assertEqual(set(metrics), set(lm.MOTIFS))
            self.assertEqual(set(examples), set(lm.MOTIFS))
            self.assertTrue(all(type(v) is float and v == 0 for v in metrics.values()))
        chart = lm._Chart([(0, 100, 0), (0, 300, 0), (1, None, 0), (200, 400, 0)])
        self.assertEqual((chart.starts, chart.ends), ([0, 200], [200, 400]))
        self.assertEqual((chart.taps, chart.lns), ([0, 0], [1, 1]))
        chart = lm._Chart([(0, None, 0), (1, 300, 0)])  # tap と LN の重複は LN
        self.assertEqual((chart.taps, chart.lns), ([0], [1]))

    def test_ranges_order_and_mirror(self):
        import random
        rng = random.Random(1)
        notes = []
        for i in range(3000):
            t = i * 60 + rng.choice((-1, 0, 1))
            for c in rng.sample(range(7), rng.randint(1, 4)):
                notes.append((t, t + rng.choice((60, 120, 240)) if rng.random() < 0.7 else None, c))
        metrics, examples = lm.analyze(notes)
        for name in lm.MOTIFS:
            self.assertTrue(0 <= metrics[name] <= 1, name)
            self.assertEqual(examples[name], sorted(examples[name]))
        mirror = [(s, e, 6 - c) for s, e, c in notes]
        self.assertEqual(lm.analyze(mirror), (metrics, examples))
        self.assertEqual(list(lm.patterns(mirror)), list(lm.patterns(notes)))
        rng.shuffle(mirror)  # 入力の順序に依存しない
        self.assertEqual(lm.analyze(mirror), (metrics, examples))


class Patterns(unittest.TestCase):
    def keys(self, notes):
        return [k for k, _ in lm.patterns(notes)]

    def test_exact_key(self):
        notes = [(0, None, 0), (100, 150, 1), (200, None, 2), (400, None, 3), (400, 500, 4)]
        key = (((1, 0), (0, 2), (4, 0), (8, 16)), (6, 6, 12))
        self.assertEqual(list(lm.patterns(notes)), [(key, 0)])
        self.assertEqual(self.keys([(s, e, 6 - c) for s, e, c in notes]), [key])
        hash(key)

    def test_distinctions(self):
        base = self.keys(rows([0], [1], [2], [3]))
        self.assertNotEqual(base, self.keys(rows([0], [1], [2], [3], length=50)))  # LN と tap
        self.assertNotEqual(base, self.keys(rows([1], [2], [3], [4])))  # 平行移動
        self.assertEqual(base, self.keys(rows([0], [1], [2], [3], step=60)))  # 速さ

    def test_rhythm_jitter(self):
        def rhythm(*times):
            return self.keys([(t, None, i) for i, t in enumerate(times)])[0][1]
        self.assertEqual(rhythm(0, 83, 167, 250), (6, 6, 6))
        self.assertEqual(rhythm(0, 41, 80, 121), (6, 6, 6))
        self.assertEqual(rhythm(0, 41, 120, 161), (6, 12, 6))
        self.assertEqual(rhythm(0, 40, 100, 140), (6, 9, 6))
        self.assertEqual(rhythm(0, 20, 520, 540), (6, 150, 6))

    def test_eligibility(self):
        self.assertEqual(self.keys(rows([0], [1], [2])), [])
        for gap, count in ((19, 0), (20, 1), (500, 1), (501, 0)):
            self.assertEqual(len(self.keys(rows([0], [1], [2], [3], step=gap))), count)
        self.assertEqual([t for _, t in lm.patterns(rows([0], [1], [2], [3], [4]))], [0, 100])

    def test_parse_notes_input(self):
        lines = ["[HitObjects]"] + [f"{36 + 73 * i},192,{i * 100},128,0,{i * 100 + 150}:0:0:0:0:" for i in range(4)]
        notes = la.parse_notes(lines)
        self.assertEqual(lm.analyze(notes)[1]["staircase_share"], [0, 100])
        self.assertEqual(self.keys(notes), [(((0, 1), (0, 2), (0, 4), (0, 8)), (6, 6, 6))])


if __name__ == "__main__":
    unittest.main()
