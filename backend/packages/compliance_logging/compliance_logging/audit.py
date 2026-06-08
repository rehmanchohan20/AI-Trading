from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Protocol


UTC = timezone.utc


@dataclass(frozen=True)
class AuditEvent:
    actor_id: str | None
    action: str
    resource: str
    resource_id: str | None
    result: str
    ip_address: str | None = None
    trace_id: str | None = None
    details: dict[str, object] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    previous_hash: str | None = None

    @property
    def event_hash(self) -> str:
        payload = asdict(self)
        payload["timestamp"] = self.timestamp.isoformat()
        canonical = json.dumps(payload, sort_keys=True, default=str, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class AuditSink(Protocol):
    def append(self, event: AuditEvent) -> None:
        ...


class InMemoryAuditSink:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def append(self, event: AuditEvent) -> None:
        self.events.append(event)


class AuditLogger:
    sensitive_keys = {"api_key", "apiSecret", "api_secret", "secret", "password", "token", "authorization"}

    def __init__(self, sink: AuditSink | None = None) -> None:
        self.sink = sink or InMemoryAuditSink()
        self._last_hash: str | None = None

    def log(
        self,
        *,
        actor_id: str | None,
        action: str,
        resource: str,
        resource_id: str | None,
        result: str,
        ip_address: str | None = None,
        trace_id: str | None = None,
        details: dict[str, object] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            actor_id=actor_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            result=result,
            ip_address=ip_address,
            trace_id=trace_id,
            details=self._redact(details or {}),
            previous_hash=self._last_hash,
        )
        self.sink.append(event)
        self._last_hash = event.event_hash
        return event

    def _redact(self, value: object) -> object:
        if isinstance(value, dict):
            redacted: dict[str, object] = {}
            for key, item in value.items():
                if key.lower() in {sensitive.lower() for sensitive in self.sensitive_keys}:
                    redacted[key] = "[REDACTED]"
                else:
                    redacted[key] = self._redact(item)
            return redacted
        if isinstance(value, list):
            return [self._redact(item) for item in value]
        return value
