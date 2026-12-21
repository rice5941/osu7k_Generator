import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent/'review'))
from server import Library, valid
from measures import bars, measure_scores
from ln_analyze import AnalyzeError, parse_header, parse_notes
from playback import hit_events, samples, scroll_points
from skin import load_skin, settings


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.songs=self.folder/'songs'
        self.songs.mkdir()
        (self.songs/'test.mp3').write_bytes(b'audio')
        (self.songs/'review.osu').write_text("""osu file format v14
[General]
AudioFilename: test.mp3
Mode: 3
[Metadata]
Title:Test
Version:Demo
[Difficulty]
CircleSize:7
[HitObjects]
36,192,1000,128,0,1800:0:0:0:0:
475,192,1500,1,0,0:0:0:0:
""",encoding='utf8')
        self.lib=Library(self.folder,self.songs,self.folder/'reviews')
        self.key=next(iter(self.lib.maps))
        self.entry=dict(id='x',start_ms=1234,end_ms=2123,text='コメント\n2行目')

    def test_read_chart_and_lane_order(self):
        self.assertEqual(self.lib.maps[self.key][1]['notes'],[(1000,1800,0),(1500,None,6)])
        self.assertEqual(self.lib.maps[self.key][1]['hits'],
                         [[1000,'normal-hitnormal',100,''],[1500,'normal-hitnormal',100,'']])

    def test_meter_change_and_partial_bar(self):
        tempo=[[100,500,4],[2600,400,4],[2600,300,3]]
        self.assertEqual(bars(tempo,[(50,None,1),(2600,4400,3)]),
                         [(-1900,100),(100,2100),(2100,2600),(2600,3500),(3500,4400)])
        self.assertEqual(bars(tempo,[(4400,None,5)])[-1],(4400,5300))
        self.assertFalse(bars(tempo,[]))

    def test_bar_rounding_and_limits(self):
        tempo=[[768,60000/185,4]]
        spans=bars(tempo,[(768,None,1),(177727,None,4)])
        self.assertEqual(len(spans),137)
        self.assertEqual(spans[70],(91579,92876))
        self.assertEqual(spans[77][1],101957)
        for beat in (0,float('nan'),.5):
            with self.assertRaises(ValueError):
                bars([[0,beat,4]],[(60000,None,2)])

    def test_measure_clips_carry_and_dan_window(self):
        class Probe:
            def __init__(self):
                self.calls=[]
            def analyze(self,raw,od):
                self.calls.append(parse_notes(parse_header(raw)[2]))
                return {'dan':{'ln':{'raw_dan':12.0}},'prism':{'ln':32,'overall':34}}
        engine=Probe()
        raw=(self.songs/'review.osu').read_bytes()
        detail=dict(tempo=[[0,500,4]],notes=[(900,4600,0),(4000,6000,1),(15000,17000,6)])
        result=measure_scores(engine,raw,detail)
        rows=result['bars']
        self.assertEqual(len(rows),9)
        self.assertEqual(engine.calls[1],[(900,2000,0)])
        self.assertEqual(engine.calls[2],[(900,4600,0),(4000,6000,1),(15000,16000,6)])
        self.assertEqual([r['carry'] for r in rows],[0,1,1,0,0,0,0,0,1])
        self.assertIsNone(rows[1]['ln'])
        self.assertEqual(rows[2]['notes'],1)
        self.assertEqual([r['dan'] for r in rows],[12,12]+[None]*7)
        self.assertEqual(result['label'],'Azimuth Dan Mid')

    def test_measure_no_estimate_and_cache(self):
        class NoDan:
            def analyze(self,raw,od):
                raise AnalyzeError('no_dan_estimate')
        self.lib.engine=NoDan()
        result=self.lib.difficulty(self.key)
        self.assertIsNone(result['full'])
        self.assertIsNone(result['bars'][0]['ln'])
        self.assertIs(result,self.lib.difficulty(self.key))
        self.assertEqual(self.lib.read(self.key)['comments'],[])

    def test_sv_distance_bpm_and_reset(self):
        rows=[x.split(',') for x in [
            '0,500,4,0,0,100,1', '1000,-50,4,0,0,70,0',
            '1250,-200,4,0,0,30,0', '1750,500,4,0,0,30,1',
            '3000,250,3,0,0,30,1', '3200,250,3,0,0,30,1',
            '3200,-200,3,0,0,30,0']]
        tempo,scroll=scroll_points(rows,3600)
        self.assertEqual(tempo[-1],[3200,250,3])
        self.assertEqual(scroll,[[0,0,1],[1000,1000,2],[1250,1500,.5],
                                 [1750,1750,1],[3000,3000,2],[3200,3400,1]])

    def test_hitsound_banks_and_overrides(self):
        rows=['36,192,500,1,0','220,192,500,128,0,900:0:0:0:20:',
              '300,192,999,1,10,1:3:0:0:', '36,192,1500,128,5,1600:2:1:1:60:',
              '200,192,1650,1,8,0:0:0:0:chord.wav']
        timing=[x.split(',') for x in ['0,500,4,0,0,40,1','1000,-100,4,1,2,30,0']]
        self.assertEqual(hit_events(rows,timing,'Soft'),[
            [500,'soft-hitnormal',40,''],
            [999,'drum-hitclap',30,'drum-hitclap2'],
            [999,'drum-hitwhistle',30,'drum-hitwhistle2'],
            [1500,'normal-hitfinish',60,'normal-hitfinish'],
            [1500,'soft-hitnormal',60,'soft-hitnormal'],
            [1650,'normal-hitnormal',30,'chord.wav']])

    def test_samples_only_read_local_audio(self):
        (self.folder/'outside.wav').write_bytes(b'private')
        (self.songs/'soft-hitnormal.ogg').write_bytes(b'abc')
        (self.songs/'clap.wav').write_bytes(b'')
        names=['soft-hitnormal','clap.wav','../outside.wav',r'..\outside.wav',
               str(self.folder/'outside.wav'),'review.osu','test.mp3:stream.wav']
        self.assertEqual(samples(self.songs,names),{'soft-hitnormal':'YWJj','clap.wav':''})

    def test_save_and_reopen(self):
        self.lib.save(self.key,dict(revision=0,comments=[self.entry]))
        saved=self.lib.read(self.key)
        self.assertEqual(saved['comments'],[self.entry])
        self.assertEqual(saved['revision'],1)
        self.assertIsNone(self.lib.save(self.key,dict(revision=0,comments=[])))
        self.assertEqual(saved,self.lib.read(self.key))
        self.assertFalse(self.lib.save(self.key,dict(revision=1,comments=[]))['comments'])

    def test_validate_comments(self):
        self.assertTrue(valid([dict(self.entry,end_ms=1234)]))
        self.assertFalse(valid([self.entry,self.entry]))
        for change in [dict(start_ms=-1),dict(end_ms=12),dict(text=' '),dict(end_ms=1.2)]:
            self.assertFalse(valid([self.entry|change]))

    def test_skin(self):
        (self.folder/'osu!.player.cfg').write_text('Skin = test\nManiaSpeed = 16\nPassword = unused')
        cfg=settings(self.folder)
        self.assertEqual(cfg['skin'],'test')
        self.assertEqual(cfg['speed'],16)
        self.assertNotIn('Password',cfg)
        png=b'\x89PNG\r\n\x1a\n'
        (self.folder/'outside.png').write_bytes(png)
        (self.songs/'in.png').write_bytes(png)
        (self.songs/'skin.ini').write_text('[Mania]\nKeys: 4\nHitPosition: 456\n'
            '[Mania]\nKeys: 7\nHitPosition: 397\nNoteImage0: in\nNoteImage1: ../outside')
        skin=load_skin(self.songs)
        self.assertEqual(skin['config']['hitposition'],'397')
        self.assertIn('noteimage0',skin['images'])
        self.assertNotIn('noteimage1',skin['images'])

    def test_score_and_key_density(self):
        png=b'\x89PNG\r\n\x1a\n'
        (self.songs/'key@2x.png').write_bytes(png)
        (self.songs/'custom-0.png').write_bytes(png)
        (self.songs/'custom-1.png').write_bytes(png)
        (self.songs/'skin.ini').write_text(
            '[Fonts]\nScorePrefix: custom\nScoreOverlap: 3\n'
            '[Mania]\nKeys: 7\nKeyImage0: key\nWidthForNoteHeightScale: 10')
        skin=load_skin(self.songs)
        self.assertEqual(skin['scoreOverlap'],3)
        self.assertEqual(skin['density']['keyimage0'],2)
        self.assertEqual(skin['density']['score-0'],1)
        self.assertIn('score-1',skin['images'])
        self.assertEqual(skin['config']['widthfornoteheightscale'],'10')


if __name__=='__main__':unittest.main()
