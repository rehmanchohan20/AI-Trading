from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Protocol


UTC = timezone.utc


class AlertPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass(frozen=True)
class Alert:
    alert_type: str
    priority: AlertPriority
    message: str
    strategy_id: str | None = None
    symbol: str | None = None
    requires_ack: bool = False
    metadata: dict[str, object] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class AlertChannel(Protocol):
    name: str

    def send(self, alert: Alert) -> None:
        ...


class InMemoryAlertChannel:
    def __init__(self, name: str) -> None:
        self.name = name
        self.sent: list[Alert] = []

    def send(self, alert: Alert) -> None:
        self.sent.append(alert)


class AlertRouter:
    default_routes = {
        AlertPriority.LOW: ("email",),
        AlertPriority.MEDIUM: ("email", "telegram"),
        AlertPriority.HIGH: ("email", "telegram", "discord"),
        AlertPriority.CRITICAL: ("email", "telegram", "discord", "push"),
    }

    def __init__(self, channels: list[AlertChannel]) -> None:
        self.channels = {channel.name: channel for channel in channels}

    def route(self, alert: Alert) -> tuple[str, ...]:
        channel_names = self.default_routes[alert.priority]
        delivered: list[str] = []
        for name in channel_names:
            channel = self.channels.get(name)
            if channel is None:
                continue
            channel.send(alert)
            delivered.append(name)
        return tuple(delivered)

    def drawdown_alert(self, *, daily_drawdown: float, strategy_id: str) -> Alert | None:
        if daily_drawdown >= 0.05:
            return Alert(
                alert_type="DAILY_DRAWDOWN_5",
                priority=AlertPriority.CRITICAL,
                message="Daily drawdown exceeded 5%; circuit breaker must halt trading for 24 hours.",
                strategy_id=strategy_id,
                requires_ack=True,
                metadata={"daily_drawdown": daily_drawdown},
            )
        if daily_drawdown >= 0.03:
            return Alert(
                alert_type="DAILY_DRAWDOWN_3",
                priority=AlertPriority.HIGH,
                message="Daily drawdown exceeded 3%; monitor risk and reduce exposure if needed.",
                strategy_id=strategy_id,
                requires_ack=True,
                metadata={"daily_drawdown": daily_drawdown},
            )
        return None

    def data_quality_alert(self, *, symbol: str, quality_score: int) -> Alert | None:
        if quality_score >= 70:
            return None
        return Alert(
            alert_type="DATA_QUALITY_SCORE_BELOW_70",
            priority=AlertPriority.HIGH,
            message=f"Data quality score for {symbol} is below 70; signals are suppressed.",
            symbol=symbol,
            requires_ack=True,
            metadata={"quality_score": quality_score},
        )
