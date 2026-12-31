"""Unit tests for the interface insertion harness on a tiny generated git history."""
import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("iic_run", pathlib.Path(__file__).resolve().parent / "run.py")
RUN = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RUN)


def sh(repo, *a):
    subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True)


def commit(repo, files, msg):
    for name, text in files.items():
        p = pathlib.Path(repo, name)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    sh(repo, "add", "-A")
    sh(repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", msg)


class InterfaceInsertionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        sh(self.repo, "init", "-q")
        commit(self.repo, {"pkg/__init__.py": "", "pkg/prov.py": "class Prov:\n    def run(self, x):\n        return x\n",
                           "pkg/a.py": "from pkg.prov import Prov\n", "pkg/b.py": "from pkg.prov import Prov\n",
                           "pkg/other.py": "X = 1\n"}, "init")
        # before window: 3 specific changes, each also touching client a
        for i in range(3):
            commit(self.repo, {"pkg/prov.py": "class Prov:\n    def run(self, x):\n        return x + %d\n" % i,
                               "pkg/a.py": "from pkg.prov import Prov\n# %d\n" % i}, "b%d" % i)
        # intervention: interface module, Prov implements it
        commit(self.repo, {"pkg/iface.py": "import abc\nclass Runner(abc.ABC):\n    @abc.abstractmethod\n"
                                           "    def run(self, x):\n        ...\n",
                           "pkg/prov.py": "from pkg.iface import Runner\nclass Prov(Runner):\n    def run(self, x):\n"
                                          "        return x\n"}, "insert")
        for i in range(3):
            commit(self.repo, {"pkg/prov.py": "from pkg.iface import Runner\nclass Prov(Runner):\n    def run(self, x):\n"
                                              "        return x * %d\n" % (i + 2)}, "a%d" % i)
        # contract change after: new public method
        commit(self.repo, {"pkg/prov.py": "from pkg.iface import Runner\nclass Prov(Runner):\n    def run(self, x):\n"
                                          "        return x\n    def more(self):\n        pass\n",
                           "pkg/b.py": "from pkg.prov import Prov\n# more\n"}, "c")

    def tearDown(self):
        self.tmp.cleanup()

    def test_detects_single_intervention(self):
        blobs = RUN.K1.Blobs(self.repo)
        hist = RUN.history(self.repo)
        ivs = RUN.interventions(self.repo, blobs, hist)
        self.assertEqual([(iv["provider"], iv["interfaces"], iv["clients"]) for iv in ivs],
                         [("pkg/prov.py", ["pkg/iface.py"], ["pkg/a.py", "pkg/b.py"])])

    def test_windows_and_classes(self):
        blobs = RUN.K1.Blobs(self.repo)
        hist = RUN.history(self.repo)
        iv = RUN.interventions(self.repo, blobs, hist)[0]
        before = RUN.window_events(blobs, hist, iv, False)
        after = RUN.window_events(blobs, hist, iv, True)
        self.assertEqual([e["class"] for e in before], ["specific"] * 3)
        self.assertEqual([e["cost"] for e in before], [1, 1, 1])
        self.assertEqual([e["class"] for e in after], ["specific"] * 3 + ["contract"])
        self.assertEqual([e["cost"] for e in after], [0, 0, 0, 1])

    def test_cohort_minimum(self):
        blobs = RUN.K1.Blobs(self.repo)
        hist = RUN.history(self.repo)
        ivs = RUN.interventions(self.repo, blobs, hist)
        for iv in ivs:
            iv["before"] = RUN.window_events(blobs, hist, iv, False)
            iv["after"] = RUN.window_events(blobs, hist, iv, True)
        s = RUN.analyze(ivs)
        self.assertEqual(s["eligible"], 1)
        self.assertEqual(s["verdict_H1"], "INSUFFICIENT_COHORT")
        st = ivs[0]["stats"]
        self.assertAlmostEqual(st["q_before_specific"], 0.5)
        self.assertAlmostEqual(st["q_after_specific"], 0.0)

    def test_analyze_pooled_pass(self):
        ivs = []
        for n in range(6):
            mk = lambda cls, cost: {"class": cls, "cost": cost, "ctrl_rate": 0.1}
            ivs.append({"commit": str(n), "clients": ["a", "b"],
                        "before": [mk("specific", 1)] * 3 + [mk("contract", 1)],
                        "after": [mk("specific", 0)] * 3 + [mk("contract", 2)]})
        s = RUN.analyze(ivs)
        self.assertEqual(s["verdict_H1"], "PASS")
        self.assertEqual(s["verdict_H2"], "PASS")
        self.assertFalse(s["H1_trend_confounded"])
        self.assertAlmostEqual(s["H3_r_star_exploratory"], 0.5 / (0.5 + 0.5))


if __name__ == "__main__":
    unittest.main()
