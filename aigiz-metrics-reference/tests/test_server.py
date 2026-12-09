import logging
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import unittest

from .support import valid_event
from plic_metrics.aggregator import TelemetryAggregator
from plic_metrics.producer import FailureIsolatedSink
from plic_metrics.server import LOOPBACK_ADDRESS, LoopbackMetricsServer

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.aggregator = TelemetryAggregator()
        self.aggregator.ingest(valid_event())
        self.server = LoopbackMetricsServer(self.aggregator, "t" * 48)
        self.server.start()
        self.url = f"http://{self.server.address[0]}:{self.server.address[1]}"

    def tearDown(self):
        self.server.close()

    def test_server_binds_loopback_and_requires_bearer_token(self):
        self.assertEqual(self.server.address[0], LOOPBACK_ADDRESS)
        with self.assertRaises(HTTPError) as denied:
            urlopen(f"{self.url}/metrics", timeout=2)
        self.assertEqual(denied.exception.code, 401)
        denied.exception.close()

        request = Request(
            f"{self.url}/metrics",
            headers={"Authorization": f"Bearer {self.server.token}"},
        )
        with urlopen(request, timeout=2) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("application/openmetrics-text", response.headers["Content-Type"])
            body = response.read().decode("utf-8")
        self.assertTrue(body.endswith("# EOF\n"))
        self.assertIn("plic_process_rss_bytes 104857600", body)

    def test_unknown_path_and_write_methods_are_rejected(self):
        request = Request(
            f"{self.url}/other",
            headers={"Authorization": f"Bearer {self.server.token}"},
        )
        with self.assertRaises(HTTPError) as missing:
            urlopen(request, timeout=2)
        self.assertEqual(missing.exception.code, 404)
        missing.exception.close()

        request = Request(f"{self.url}/metrics", data=b"{}", method="POST")
        with self.assertRaises(HTTPError) as denied:
            urlopen(request, timeout=2)
        self.assertEqual(denied.exception.code, 405)
        denied.exception.close()

    def test_server_rejects_weak_token_and_non_loopback_port_input(self):
        with self.assertRaises(ValueError):
            LoopbackMetricsServer(self.aggregator, "short")
        with self.assertRaises(ValueError):
            LoopbackMetricsServer(self.aggregator, "x" * 48, port=-1)


class FailureIsolationTests(unittest.TestCase):
    def test_telemetry_exception_does_not_escape_to_producer(self):
        class BrokenSink:
            def ingest(self, event):
                raise RuntimeError("event contains private text")

        logger = logging.getLogger("plic_metrics.test_failure_isolation")
        with self.assertLogs(logger, level="ERROR") as captured:
            accepted = FailureIsolatedSink(BrokenSink(), logger).submit(
                {"privateChatText": "secret"}
            )
        self.assertFalse(accepted)
        output = "\n".join(captured.output)
        self.assertIn("internal_error", output)
        self.assertNotIn("private", output)


if __name__ == "__main__":
    unittest.main()
