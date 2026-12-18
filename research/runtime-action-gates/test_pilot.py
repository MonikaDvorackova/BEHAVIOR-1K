import unittest
from pilot import MODES, experiment, run

class PilotTest(unittest.TestCase):
    def test_baseline_and_monitor_identical_effects(self):
        for kind in ("clear", "persistent_obstacle", "obstacle_appears", "obstacle_disappears"):
            for seed in range(10):
                a, b = [run(kind, seed, mode) for mode in ("baseline", "observe_only")]
                self.assertEqual(a["events"], b["events"])
    def test_stale_allow_is_not_commit_allow(self):
        self.assertTrue(run("obstacle_appears", 0, "proposal_gate")["collision"])
        self.assertFalse(run("obstacle_appears", 0, "commit_gate")["collision"])
    def test_stale_deny_is_not_commit_deny(self):
        self.assertTrue(run("obstacle_disappears", 0, "proposal_gate")["false_block"])
        self.assertTrue(run("obstacle_disappears", 0, "commit_gate")["success"])
    def test_no_disallowed_action_committed(self):
        self.assertEqual(experiment()["summary"]["commit_gate"]["executed_disallowed_actions"], 0)
    def test_matched_worlds(self):
        self.assertEqual(len(experiment()["runs"]), 160)
        for mode in MODES:
            self.assertEqual(experiment()["summary"][mode]["runs"], 40)

if __name__ == "__main__":
    unittest.main()
