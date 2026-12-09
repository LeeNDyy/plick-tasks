import gc
from datetime import datetime, timedelta, timezone
import tracemalloc
import unittest

from .support import valid_event
from plic_metrics.aggregator import SERIES_BUDGET, TelemetryAggregator
from plic_metrics.openmetrics import render_openmetrics

EVENTS = 100_000
CURRENT_MEMORY_BUDGET = 64 * 1024
PEAK_MEMORY_BUDGET = 256 * 1024


class BoundedStressTests(unittest.TestCase):
    def test_accelerated_24_hour_replay_needs_no_sleep_or_retention(self):
        aggregator = TelemetryAggregator()
        start = datetime(2026, 12, 7, tzinfo=timezone.utc)

        for hour in range(24):
            event = valid_event()
            event["timestamp"] = (start + timedelta(hours=hour)).isoformat().replace(
                "+00:00", "Z"
            )
            self.assertTrue(aggregator.ingest(event))

        snapshot = aggregator.snapshot()
        self.assertEqual(snapshot["histograms"]["total"]["count"], 24)
        self.assertEqual(snapshot["tool_results"]["success"], 1)

    def test_100k_events_keep_series_and_memory_bounded(self):
        aggregator = TelemetryAggregator()
        gc.collect()
        tracemalloc.start()
        try:
            baseline_current, _ = tracemalloc.get_traced_memory()
            for index in range(EVENTS):
                event = valid_event(
                    timestamp={
                        "timestamp": (
                            "2026-12-07T10:00:00Z"
                            if index % 2 == 0
                            else "2001-01-01T00:00:00-11:00"
                        )
                    },
                    model={"id": f"synthetic-{index}-9B"},
                    request={
                        "state": "completed",
                        "ttftMs": index % 70000,
                        "totalMs": (index % 70000) + 1,
                        "tokensGenerated": index % 1000,
                        "toolSuccessCount": index,
                        "toolErrorCount": index,
                        "errorCode": f"fixture-private-{index}",
                        "restartCount": index // 10000,
                        "hungCount": index // 20000,
                    },
                )
                self.assertTrue(aggregator.ingest(event))
            del event
            gc.collect()
            current, peak = tracemalloc.get_traced_memory()
            snapshot = aggregator.snapshot()
        finally:
            tracemalloc.stop()

        self.assertEqual(snapshot["histograms"]["total"]["count"], EVENTS)
        self.assertEqual(snapshot["tool_results"]["success"], EVENTS - 1)
        self.assertEqual(snapshot["tool_results"]["error"], EVENTS - 1)
        self.assertEqual(snapshot["restart_total"], 9)
        self.assertEqual(snapshot["hung_total"], 4)
        self.assertLessEqual(current - baseline_current, CURRENT_MEMORY_BUDGET)
        self.assertLessEqual(peak - baseline_current, PEAK_MEMORY_BUDGET)
        print(
            "MEASUREMENT "
            f"events={EVENTS} series={SERIES_BUDGET} "
            f"current_growth_bytes={current - baseline_current} "
            f"peak_growth_bytes={peak - baseline_current} "
            f"current_limit_bytes={CURRENT_MEMORY_BUDGET} "
            f"peak_limit_bytes={PEAK_MEMORY_BUDGET}"
        )
        exposition = render_openmetrics(snapshot)
        series = [line for line in exposition.splitlines() if line and not line.startswith("#")]
        self.assertEqual(len(series), SERIES_BUDGET)
        self.assertNotIn("fixture-private", exposition)
        self.assertNotIn("synthetic-99999", exposition)


if __name__ == "__main__":
    unittest.main()
