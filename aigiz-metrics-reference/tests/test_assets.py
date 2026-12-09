import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source"))

from plic_metrics.aggregator import TelemetryAggregator
from plic_metrics.openmetrics import render_openmetrics


class HandoffAssetTests(unittest.TestCase):
    def test_dashboard_is_valid_json_with_required_panels(self):
        dashboard_path = Path(__file__).resolve().parents[1] / "dashboard.json"
        with dashboard_path.open(encoding="utf-8") as dashboard_file:
            dashboard = json.load(dashboard_file)

        self.assertEqual(dashboard["title"], "Plic Local Observability")
        titles = {panel["title"] for panel in dashboard["panels"]}
        self.assertTrue(
            {
                "Resident memory",
                "Process CPU",
                "Request queue depth",
                "Request latency p95",
                "Generation throughput",
                "Tool errors",
                "Runtime restarts and hangs",
            }.issubset(titles)
        )

    def test_openmetrics_sample_matches_synthetic_fixture(self):
        metrics_root = Path(__file__).resolve().parents[1]
        with (metrics_root / "fixtures" / "valid_event.json").open(
            encoding="utf-8"
        ) as event_file:
            event = json.load(event_file)
        aggregator = TelemetryAggregator()
        self.assertTrue(aggregator.ingest(event))

        expected = render_openmetrics(aggregator.snapshot())
        actual = (metrics_root / "samples" / "metrics.openmetrics").read_text(
            encoding="utf-8"
        )
        self.assertEqual(actual, expected)
        self.assertEqual(
            len([line for line in actual.splitlines() if line and not line.startswith("#")]),
            80,
        )


if __name__ == "__main__":
    unittest.main()
