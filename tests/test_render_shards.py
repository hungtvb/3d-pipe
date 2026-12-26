import unittest
from pipeline.render_shards import make_matrix

def plan(ns):
    p = 0
    rows = []
    for i,n in enumerate(ns,1):
        rows.append(dict(id=i,start_frame=p,end_frame=p+n,frames24=n,frames12=(n+1)//2))
        p += n
    return rows

class Shots(unittest.TestCase):
    def test_balance(self):
        bins = make_matrix(plan([50,60,70,80,90,100,111]), 3)
        self.assertEqual(len(bins),3)
        self.assertLessEqual(max(b["frame_count"] for b in bins)-min(b["frame_count"] for b in bins), 25)
        self.assertEqual(sum(b["frame_count"] for b in bins),281)
        self.assertEqual(bins,make_matrix(plan([50,60,70,80,90,100,111]),3))
    def test_exact_assignment(self):
        bins=make_matrix(plan([101,102,103,104]),4)
        self.assertCountEqual([x for b in bins for x in b["shot_ids"].split(",")],list("1234"))
    def test_gap_rejected(self):
        p=plan([23,24]); p[1]["start_frame"]+=1
        with self.assertRaises(ValueError):make_matrix(p,2)
    def test_duplicate_rejected(self):
        p=plan([23,24]);p[1]["id"]=1
        with self.assertRaises(ValueError):make_matrix(p,2)
    def test_native_24(self):
        p=plan([23,24,25])
        for sh in p:sh.update(render_fps=24,frames_render=sh["frames24"])
        self.assertEqual(sum(b["frame_count"] for b in make_matrix(p,2)),72)
    def test_bad_frames_rejected(self):
        p=plan([23]);p[0]["frames12"]=2
        with self.assertRaises(ValueError):make_matrix(p,2)

if __name__=="__main__": unittest.main()
