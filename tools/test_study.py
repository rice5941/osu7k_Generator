import unittest
from study import describe, robustness
from gallery import tails

class ArrangementTest(unittest.TestCase):
    def test_chord_width(self):
        ns=[(i*80,i*80+60 if c<i%5 else None,c) for i in range(80) for c in range(4)]
        m,ex=describe(ns)
        self.assertEqual(len(ex['mixed4']),48)
        self.assertEqual(m['four_ln4'],16)
        self.assertAlmostEqual(robustness(ns)[0]['mixed_4'],.6)
    def test_contrast(self):
        ns=[(i*80,i*80+40 if i//16%2 else None,i%7) for i in range(64)]
        m,ex=describe(ns)
        self.assertEqual(m['block_ln_swing'],1)
        self.assertEqual(ex['switch'],[1280,2560,3840])
    def test_repeat(self):
        ns=[(i*80,i*80+50 if i%8==4 else None,i%4) for i in range(64)]
        m,ex=describe(ns)
        self.assertIn(0,ex['revoice4'])
        self.assertLessEqual(m['lanes_ln4'],m['lanes4'])
    def test_release(self):
        m=dict(md5='x',title='song',version='test',ln_dan_label='test')
        for ends,label in [([80,160,240,320],'separate'),([320]*4,'together'),
                           ([320,400,480,560],'legato'),([240,320,240,320],'other')]:
            ns=[(80*i,e,i+1) for i,e in enumerate(ends)]
            self.assertEqual(next(tails(m,ns))['tail'],label)

