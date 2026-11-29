import unittest
from labels import label,status
B={'time':'2024-01-01T00:00:00+00:00','text':'Status: Accepted'}
def row(date,text,ok=True):return {'time':date+'T00:00:00+00:00','text':text,'identity_verified':ok,'history_complete':ok}
class Labels(unittest.TestCase):
    def test_status(self):
        self.assertEqual(status('Status: Accepted'),'accepted')
        for text in ['This might be superseded.','Status: Accepted\nStatus: Superseded','```\nStatus: Superseded\n```','Status: Accepted / Superseded']:self.assertIsNone(status(text))
    def test_events(self):
        self.assertEqual(label(B,[row('2024-03-01','Status: Superseded')]),'positive')
        self.assertEqual(label(B,[row('2025-01-01','Status: Superseded')]),'negative')
        self.assertEqual(label(B,[row('2024-12-31','Status: Accepted')]),'negative')
    def test_censor(self):
        for seq in [[],[row('2024-03-01','Status: Accepted')],[row('2024-03-01',None)],[row('2024-03-01','Status: Superseded',False)],[row('2024-03-01','Status: Deprecated')]]:self.assertEqual(label(B,seq),'unknown')
    def test_order(self):
        with self.assertRaises(ValueError):label(B,[row('2023-12-31','Status: Accepted')])
    def test_markdown_forms(self):
        for text in ['**Status:** Accepted','**Status**: Accepted','Status: **Accepted**','## Status\n\nAccepted\n\n## Context\nA choice']:
            self.assertEqual(status(text),'accepted',text)
        for text in ['    Status: Superseded','## Status\n    Superseded','<!--\nStatus: Superseded\n-->','intro <!--\nStatus: Superseded\n-->','<pre>\nStatus: Superseded\n</pre>','````\n~~~\nStatus: Superseded\n````','## Status\nAccepted\nSuperseded','Status: Accepted\nStatus: Accepted / Superseded']:
            self.assertIsNone(status(text),text)
    def test_boundary(self):
        self.assertEqual(label(B,[row('2024-12-31','Status: Accepted'),row('2024-12-31','Status: Superseded')]),'positive')
        self.assertEqual(label(B,[{'time':'2025-01-01T00:00:00+00:00','text':None,'identity_verified':False,'history_complete':True}]),'negative')
if __name__=='__main__':unittest.main(verbosity=2)
