import unittest

import win_optimizer


class ProfileSelectionTests(unittest.TestCase):
    def setUp(self):
        self.items = [
            {"key": "windowed-optimizations", "state": "warn", "fix": lambda: None},
            {"key": "vrr-optimization", "state": "warn", "fix": lambda: None},
            {"key": "cs2-high-performance-gpu", "state": "warn", "fix": lambda: None},
            {"key": "disable-gamedvr", "state": "warn", "fix": lambda: None},
            {"key": "disable-xbox-capture", "state": "warn", "fix": lambda: None},
            {"key": "cs2-high-performance-gpu", "state": "info", "fix": None},
        ]

    def test_profiles_only_select_available_actionable_settings(self):
        self.assertEqual(win_optimizer.get_profile_selection(self.items, "default"), set())
        self.assertEqual(win_optimizer.get_profile_selection(self.items, "balanced"), {4})
        self.assertEqual(win_optimizer.get_profile_selection(self.items, "cs2"), {3})
        self.assertEqual(win_optimizer.get_profile_selection(self.items, "gaming"), {1, 2, 3, 4, 5})

    def test_unknown_profile_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown profile"):
            win_optimizer.get_profile_selection(self.items, "turbo")


if __name__ == "__main__":
    unittest.main()
