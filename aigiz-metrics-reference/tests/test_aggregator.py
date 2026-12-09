import re
import unittest

from .support import valid_event
from plic_metrics.aggregator import (
    BACKENDS,
    ERROR_CLASSES,
    INVALID_REASONS,
    MODEL_CLASSES,
    PLATFORM_METRICS,
    PRESSURES,
    REQUEST_STATES,
    SERIES_BUDGET,
    TOOL_RESULTS,
    TelemetryAggregator,
)
from plic_metrics.openmetrics import render_openmetrics

class AggregatorTests(unittest.TestCase):
    def test_empty_aggregator_does_not_invent_model_or_request_state(self):
        exposition = render_openmetrics(TelemetryAggregator().snapshot())
        self.assertIn('plic_model_selected{model_class="unknown"} 0', exposition)
        self.assertIn('plic_request_state{request_state="idle"} 0', exposition)
        self.assertNotIn("plic_process_rss_bytes ", exposition)

    def test_valid_event_aggregates_fields_without_retaining_model_id(self):
        aggregator = TelemetryAggregator()
        event = valid_event()

        self.assertTrue(aggregator.ingest(event))
        snapshot = aggregator.snapshot()

        self.assertEqual(snapshot["gauges"]["process_rss_bytes"], 104857600)
        self.assertEqual(snapshot["gauges"]["tokens_per_second"], 20.0)
        self.assertEqual(snapshot["selected_model"], "4B")
        self.assertEqual(snapshot["loaded_model"], "4B")
        self.assertEqual(snapshot["histograms"]["ttft"]["count"], 1)
        self.assertEqual(snapshot["histograms"]["total"]["sum"], 1200)
        exposition = render_openmetrics(snapshot)
        self.assertIn('plic_request_ttft_milliseconds_bucket{le="100"} 0', exposition)
        self.assertIn('plic_request_ttft_milliseconds_bucket{le="250"} 1', exposition)
        self.assertEqual(snapshot["tool_results"], {"success": 1, "error": 0})
        self.assertNotIn("mock-model-4B", repr(snapshot))

    def test_unknown_properties_and_values_are_rejected_and_counted(self):
        aggregator = TelemetryAggregator()
        extra_field = valid_event()
        extra_field["privateChatText"] = "fixture-only private text"
        unknown_backend = valid_event()
        unknown_backend["model"]["backend"] = "future-accelerator"
        negative_memory = valid_event()
        negative_memory["process"]["rssBytes"] = -1

        self.assertFalse(aggregator.ingest(extra_field))
        self.assertFalse(aggregator.ingest(unknown_backend))
        self.assertFalse(aggregator.ingest(negative_memory))
        snapshot = aggregator.snapshot()
        self.assertEqual(snapshot["invalid_events"]["unknown"], 2)
        self.assertEqual(snapshot["invalid_events"]["out_of_range"], 1)
        exposition = render_openmetrics(snapshot)
        self.assertNotIn("privateChatText", exposition)
        self.assertNotIn("fixture-only private text", exposition)
        self.assertNotIn("future-accelerator", exposition)

    def test_missing_fields_and_invalid_types_have_bounded_reasons(self):
        aggregator = TelemetryAggregator()
        self.assertFalse(aggregator.ingest({"timestamp": "2026-12-07T10:00:00Z"}))
        invalid = valid_event()
        invalid["process"]["cpuPercent"] = True
        self.assertFalse(aggregator.ingest(invalid))
        invalid_timestamp = valid_event()
        invalid_timestamp["timestamp"] = "not-a-timestamp"
        self.assertFalse(aggregator.ingest(invalid_timestamp))

        counts = aggregator.snapshot()["invalid_events"]
        self.assertEqual(counts["missing_field"], 1)
        self.assertEqual(counts["invalid_type"], 1)
        self.assertEqual(counts["malformed"], 1)
        self.assertEqual(set(counts), set(INVALID_REASONS))
        exposition = render_openmetrics(aggregator.snapshot())
        self.assertIn('plic_invalid_events_total{validation_reason="missing_field"} 1', exposition)

    def test_numeric_fields_have_explicit_resource_bounds(self):
        aggregator = TelemetryAggregator()
        oversized_integer = valid_event()
        oversized_integer["process"]["rssBytes"] = 10**100
        oversized_float = valid_event()
        oversized_float["process"]["cpuPercent"] = 1e100

        self.assertFalse(aggregator.ingest(oversized_integer))
        self.assertFalse(aggregator.ingest(oversized_float))
        self.assertEqual(aggregator.snapshot()["invalid_events"]["out_of_range"], 2)

    def test_optional_platform_fields_are_unknown_not_zero(self):
        aggregator = TelemetryAggregator()
        event = valid_event()
        del event["process"]["swapBytes"]
        del event["process"]["treeRssBytes"]
        del event["process"]["memoryPressure"]
        del event["model"]["backend"]

        self.assertTrue(aggregator.ingest(event))
        snapshot = aggregator.snapshot()
        self.assertIsNone(snapshot["gauges"]["process_swap_bytes"])
        self.assertIsNone(snapshot["gauges"]["process_tree_rss_bytes"])
        self.assertEqual(snapshot["pressure"], "unknown")
        self.assertEqual(snapshot["backend"], "unknown")
        self.assertEqual(
            snapshot["platform_available"],
            {
                "backend": False,
                "memory_pressure": False,
                "swap_bytes": False,
                "tree_rss_bytes": False,
            },
        )
        exposition = render_openmetrics(snapshot)
        self.assertNotIn("plic_process_swap_bytes ", exposition)
        self.assertIn("plic_platform_swap_available 0", exposition)
        self.assertIn('plic_memory_pressure{pressure="unknown"} 1', exposition)
        self.assertIn('plic_inference_backend_info{backend="unknown"} 1', exposition)

    def test_selected_but_unloaded_model_is_not_reported_as_loaded(self):
        aggregator = TelemetryAggregator()
        aggregator.ingest(valid_event(model={"id": "test-9B", "loaded": False}))
        snapshot = aggregator.snapshot()
        exposition = render_openmetrics(snapshot)

        self.assertEqual(snapshot["selected_model"], "9B")
        self.assertIsNone(snapshot["loaded_model"])
        self.assertIn('plic_model_selected{model_class="9B"} 1', exposition)
        self.assertIn('plic_model_loaded{model_class="9B"} 0', exposition)
        self.assertIn('plic_request_state{request_state="completed"} 1', exposition)

    def test_stop_and_tool_counters_use_transitions_and_deltas(self):
        aggregator = TelemetryAggregator()
        for state, errors, error_code in (
            ("running", 0, None),
            ("stopping", 1, "timeout"),
            ("cancelled", 1, "timeout"),
            ("queued", 1, "timeout"),
            ("stopping", 2, "backend_unavailable"),
        ):
            request = {
                "state": state,
                "toolErrorCount": errors,
                "toolSuccessCount": 3,
            }
            if error_code is not None:
                request["errorCode"] = error_code
            self.assertTrue(aggregator.ingest(valid_event(request=request)))

        snapshot = aggregator.snapshot()
        self.assertEqual(snapshot["stop_total"], 2)
        self.assertEqual(snapshot["tool_results"], {"success": 3, "error": 2})
        self.assertEqual(snapshot["tool_errors"]["timeout"], 1)
        self.assertEqual(snapshot["tool_errors"]["backend_unavailable"], 1)
        self.assertEqual(snapshot["tool_errors"]["other"], 0)

    def test_error_text_is_not_classified_by_substring(self):
        aggregator = TelemetryAggregator()
        aggregator.ingest(
            valid_event(
                request={
                    "state": "failed",
                    "toolErrorCount": 1,
                    "errorCode": "timeout secret prompt from user",
                }
            )
        )
        snapshot = aggregator.snapshot()
        exposition = render_openmetrics(snapshot)
        self.assertEqual(snapshot["tool_errors"]["other"], 1)
        self.assertNotIn("secret prompt", exposition)
        self.assertNotIn("timeout secret", exposition)

    def test_clock_jump_does_not_change_bounded_lifetime_aggregation(self):
        aggregator = TelemetryAggregator()
        first = valid_event()
        second = valid_event()
        second["timestamp"] = "2001-01-01T00:00:00-11:00"
        aggregator.ingest(first)
        aggregator.ingest(second)
        self.assertEqual(aggregator.snapshot()["histograms"]["total"]["count"], 2)

    def test_rendered_series_budget_is_exact_and_labels_are_fixed(self):
        aggregator = TelemetryAggregator()
        aggregator.ingest(valid_event())
        lines = render_openmetrics(aggregator.snapshot()).splitlines()
        series = [line for line in lines if line and not line.startswith("#")]

        self.assertEqual(len(series), SERIES_BUDGET)
        self.assertEqual(SERIES_BUDGET, 80)
        label_names = set(
            re.findall(r"\{([a-z_]+)=", "\n".join(series))
        )
        self.assertLessEqual(
            label_names,
            {
                "model_class",
                "backend",
                "request_state",
                "pressure",
                "tool_result",
                "error_class",
                "validation_reason",
                "le",
            },
        )
        self.assertEqual(MODEL_CLASSES, ("4B", "9B", "other", "unknown"))
        self.assertEqual(len(BACKENDS), 8)
        self.assertEqual(len(PRESSURES), 4)
        self.assertEqual(len(REQUEST_STATES), 7)
        self.assertEqual(len(TOOL_RESULTS), 2)
        self.assertEqual(len(ERROR_CLASSES), 6)
        self.assertEqual(len(PLATFORM_METRICS), 4)


if __name__ == "__main__":
    unittest.main()
