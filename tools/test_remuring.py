import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from remuring import analyze


class RhythmTest(unittest.TestCase):
    def score(self, events, keys=7):
        with TemporaryDirectory() as folder:
            p = Path(folder)/'sample.osu'
            lines = ['[General]','Mode:3','[Difficulty]',f'CircleSize:{keys}',
                     '[TimingPoints]','0,480,4,2,0,100,1,0','480,-50,4,2,0,100,0,0',
                     '960,600,4,2,0,100,1,0','[HitObjects]']
            for t,k,e in events:
                lines.append(f'{(2*k-1)*512//14},192,{t},{128 if e else 1},0,{e}:0:0:0:0:')
            p.write_text('\n'.join(lines),encoding='utf8')
            return analyze(p)['examples']

    def test_swing_and_tempo(self):
        x=self.score([(t,1,0) for t in [0,320,480,640,800,960,1164,1260,1360]])
        self.assertEqual(len(x['swing']),1)
        self.assertEqual([r['isolated'] for r in x['full_triplets']],[True,False])

    def test_tail_and_gap(self):
        x=self.score([(0,1,360),(0,2,361),(80,3,364),(160,4,365),(240,6,900),(550,7,900)])
        self.assertEqual([d['keys'] for d in x['delay_ln_chord']], [[[1,2],[3]]])

    def test_rate(self):
        x=self.score([(t,1,0) for t in [0,60,120,180,480,560,640]])
        self.assertEqual(x['burst_32nd'][0]['rows'],4)
        self.assertEqual(x['burst_24th'][0]['rows'],3)

    def test_reject_non_7k(self):
        with self.assertRaises(ValueError):
            self.score([],4)
