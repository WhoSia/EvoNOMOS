import unittest
from tools.delta_n_estimator import estimate


class DeltaTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(cluster=i,kind=k,concrete=c,interface=t)
                     for i in range(10) for k,c,t in [('S',5,1),('K',1,2)]]

    def test_crossing_and_reproducibility(self):
        x=estimate(self.rows,3,200,9)
        self.assertAlmostEqual(x['r'],.5)
        self.assertAlmostEqual(x['a'],4)
        self.assertAlmostEqual(x['b'],1)
        self.assertAlmostEqual(x['n_star'],2)
        self.assertEqual(x,estimate(self.rows,3,200,9))

    def test_no_gain_and_tie(self):
        rows=[dict(e,interface=e['concrete']) for e in self.rows]
        x=estimate(rows,3,100)
        self.assertIsNone(x['n_star'])
        self.assertIsNone(x['n_star_ci'])
        self.assertEqual(x['g'],0)

    def test_invalid(self):
        for rows,h in [(self.rows,-1),(self.rows[:2],1),([],1)]:
            with self.assertRaises(ValueError): estimate(rows,h,100)
        with self.assertRaises(ValueError): estimate(self.rows,1,100,nonadditive=True)
        rows=[dict(e,kind='UNKNOWN') for e in self.rows]
        with self.assertRaises(ValueError): estimate(rows,1,100)

    def test_negative_net_and_zero_h(self):
        rows=[dict(e,interface=e['concrete']+1) for e in self.rows]
        x=estimate(rows,0,100)
        self.assertLess(x['g'],0)
        self.assertIsNone(x['n_star'])


if __name__ == '__main__':
    unittest.main()
