import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from compliance_logging import AuditLogger, InMemoryAuditSink


class ComplianceLoggingTests(unittest.TestCase):
    def test_redacts_sensitive_details_and_hash_chains_events(self) -> None:
        sink = InMemoryAuditSink()
        logger = AuditLogger(sink)
        first = logger.log(
            actor_id="u1",
            action="api_key_create",
            resource="api_keys",
            resource_id="k1",
            result="success",
            details={"api_key": "secret", "nested": {"password": "pw"}, "safe": "ok"},
        )
        second = logger.log(
            actor_id="u1",
            action="trade_submit",
            resource="orders",
            resource_id="o1",
            result="rejected",
        )

        self.assertEqual(sink.events[0].details["api_key"], "[REDACTED]")
        self.assertEqual(sink.events[0].details["nested"]["password"], "[REDACTED]")
        self.assertEqual(sink.events[0].details["safe"], "ok")
        self.assertEqual(second.previous_hash, first.event_hash)


if __name__ == "__main__":
    unittest.main()
