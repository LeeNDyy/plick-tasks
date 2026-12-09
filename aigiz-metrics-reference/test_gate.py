import unittest

from gate import Check, Status, summarize
from telemetry import bounded_summary


class GateTest(unittest.TestCase):
    def test_native_missing_is_not_pass(self):
        result = summarize([Check("portable", Status.PASS, "sha"),
                            Check("windows-native", Status.NOT_EVALUATED, "no host")])
        self.assertEqual(result["status"], "not_evaluated")

    def test_unknown_metric_is_dropped(self):
        result = bounded_summary([{"rss_bytes": 10, "chat_text": "secret"}])
        self.assertNotIn("chat_text", result)


if __name__ == "__main__":
    unittest.main()

