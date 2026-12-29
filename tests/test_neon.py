import sys, unittest, tempfile, re
from pathlib import Path
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import refresh, design, dashboard, neon

class Profile(unittest.TestCase):
    def test_runs(self):
        for v,n in [([],0),([0]*365,0),([1]*365,365),([0,4,8,0,1],2),([0,1,2,4],3)]:
            dates=[datetime(2026,1,1).date()+timedelta(days=i) for i in range(len(v))]
            self.assertEqual(neon.runs(dates,v)[2],n)
    def test_assets(self):
        for path in re.findall(r'\./(assets/[\w./-]+|Resume.md)',(root/'README.md').read_text(encoding='utf8')):
            self.assertTrue((root/path).is_file(),path)
        for svg in (root/'assets/studio').glob('*.svg'):
            ET.parse(svg)
    def test_refresh(self):
        now=datetime(2026,12,29,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp, patch.object(design,'d',Path(tmp)):
            for n in (0,2):
                days={now.date()-timedelta(days=i):n for i in range(365)}
                refresh.render(now,days,[365*n,95,0,0,0,0,0],dashboard.render_languages({'Python':1},1,1))
                self.assertEqual(len(list(Path(tmp).glob('*.svg'))),7)
                self.assertIn('>365<' if n else '>0<',(Path(tmp)/'streak.svg').read_text(encoding='utf8'))
            with self.assertRaises(ValueError):
                refresh.render(now,{},[0]*7,'')
            with self.assertRaises(ValueError):
                refresh.render(now,days,[0]*7,'')
    def test_dates(self):
        days=[datetime(2025,12,29).date()+timedelta(days=i) for i in range(6)]
        self.assertEqual(neon.runs(days,[0,1,1,1,1,0]),(4,'30 Dec 2025 – 2 Jan 2026',4,'30 Dec 2025 – 2 Jan 2026'))
        self.assertEqual(neon.runs(days,[0,1,1,1,0,0])[0],0)
    def test_mock_collection(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(design,'d',Path(tmp)):
            def sample(now):
                days={now.date()-timedelta(days=i):0 for i in range(365)}
                days[now.date()]=127
                return dict(activity=dict(days=days,contributions=127,commits=66,pulls=3,reviews=2),repos=[dict(fork=False,stargazers_count=4)],followers=33,languages={'Python':10},scanned=1,eligible=1)
            with patch.object(dashboard,'collect',side_effect=sample):
                refresh.main()
            for p in Path(tmp).glob('*.svg'):
                ET.parse(p)
            self.assertEqual(len(ET.parse(Path(tmp)/'line.svg').findall('.//{*}circle')),30)
            self.assertIn('>127<',(Path(tmp)/'streak.svg').read_text(encoding='utf8'))
            self.assertIn('>66<',(Path(tmp)/'stats.svg').read_text(encoding='utf8'))
