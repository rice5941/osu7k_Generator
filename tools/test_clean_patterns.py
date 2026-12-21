import unittest

from clean_patterns import detect
from study_clean import measure


def notes(spec, step=80):
    return [(i*step, None, int(k)-1) for i,row in enumerate(spec.split()) for k in row]


class Patterns(unittest.TestCase):
    def test_chord_accents(self):
        result = measure(notes('1357 24 35 46 1257'))
        self.assertEqual(result['parallel'], 5)
        self.assertEqual(result['clear'], 5)
        self.assertEqual(result['stair'], 5)
        hidden = measure(notes('13 26 35 47'))
        self.assertEqual(hidden['stair'], 4)
        self.assertEqual(hidden['clear'], 0)

    def test_fan(self):
        result = measure(notes('147 26 35 4 35 26 147'))
        self.assertEqual(result['fan'], 7)
        self.assertEqual(result['clear'], 7)

    def test_hands_and_fixed_pair(self):
        result = measure(notes('56 3 456 12 456 123 56 123 56'))
        self.assertEqual(result['hands'], 9)
        self.assertEqual(result['varied'], 1)
        self.assertEqual(result['pair'], 4)  # the final 123 56 123 56
        other = measure(notes('12 67 12 67'))
        self.assertEqual(other['pair'], 4)
        self.assertEqual(other['varied'], 0)
        self.assertEqual(other['mixed'], 4)
        self.assertEqual(measure(notes('12 67 4 67'))['hands'], 0)

    def test_timings(self):
        for interval in (20, 300):
            self.assertEqual(measure(notes('1 2 3 4', interval))['clear'], 0)
        seq = notes('1 2 3 4')
        seq[-1] = (249, None, 3)
        self.assertEqual(measure(seq)['clear'], 0)
        self.assertEqual(detect([(0,None,2),(3,None,0),(4,None,1)])[0],
                         [(0,(1,3)),(4,(2,))])

    def test_hold_does_not_add_a_row(self):
        seq = [(0,240,6)] + notes('1 2 3 4')
        result = measure(seq)
        self.assertEqual(result['single'], 4)
        self.assertEqual(result['clear_held'], 2)
        self.assertEqual(result['rows'], 4)
