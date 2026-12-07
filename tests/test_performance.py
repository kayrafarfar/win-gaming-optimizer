import os
import tempfile
import unittest

from performance import compare_snapshots, summarize_presentmon_csv


class PresentMonCsvTests(unittest.TestCase):
    def test_summarizes_frame_times_and_filters_application(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "capture.csv")
            with open(path, "w", encoding="utf-8") as file:
                file.write("Application,MsBetweenDisplayChange\n")
                file.write("cs2.exe,10\n")
                file.write("cs2.exe,20\n")
                file.write("other.exe,100\n")
                file.write("cs2.exe,0\n")

            result = summarize_presentmon_csv(path, "cs2.exe")

        self.assertEqual(result["sample_count"], 2)
        self.assertEqual(result["average_frame_time_ms"], 15.0)
        self.assertEqual(result["average_fps"], 66.67)
        self.assertEqual(result["p95_frame_time_ms"], 20.0)

    def test_rejects_csv_without_a_supported_frame_time_column(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "capture.csv")
            with open(path, "w", encoding="utf-8") as file:
                file.write("Application,Duration\ncs2.exe,10\n")

            with self.assertRaisesRegex(ValueError, "frame-time column"):
                summarize_presentmon_csv(path)

    def test_requires_application_column_when_filtering(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "capture.csv")
            with open(path, "w", encoding="utf-8") as file:
                file.write("MsBetweenPresents\n16.7\n")

            with self.assertRaisesRegex(ValueError, "Application column"):
                summarize_presentmon_csv(path, "cs2.exe")


class SnapshotComparisonTests(unittest.TestCase):
    def test_reports_metric_deltas(self):
        result = compare_snapshots(
            {"average_fps": 100, "cpu_usage_percent": 60},
            {"average_fps": 110, "cpu_usage_percent": 50},
        )

        self.assertEqual(result["fps"]["delta_percent"], 10.0)
        self.assertEqual(result["cpu_usage_percent"]["delta"], -10.0)


if __name__ == "__main__":
    unittest.main()
