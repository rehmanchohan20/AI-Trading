from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping


UTC = timezone.utc


class SignalAction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class TradeSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LIMIT = "STOP_LIMIT"
    OCO = "OCO"
    TRAILING_STOP = "TRAILING_STOP"


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    SUBMITTED = "SUBMITTED"
    OPEN = "OPEN"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


@dataclass(frozen=True)
class Candle:
    symbol: str
    exchange: str
    timeframe: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

    def __post_init__(self) -> None:
        if self.timestamp.tzinfo is None:
            raise ValueError("candle timestamp must be timezone-aware UTC")
        if min(self.open, self.high, self.low, self.close) <= 0:
            raise ValueError("candle prices must be positive")
        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("candle high/low are inconsistent with open/close")
        if self.volume < 0:
            raise ValueError("candle volume cannot be negative")


@dataclass(frozen=True)
class FeeSchedule:
    maker_fee_rate: float = 0.0004
    taker_fee_rate: float = 0.0010
    funding_rate_per_8h: float = 0.0

    def round_trip_fee_rate(self, use_taker: bool = True) -> float:
        rate = self.taker_fee_rate if use_taker else self.maker_fee_rate
        return 2.0 * rate


@dataclass(frozen=True)
class Signal:
    symbol: str
    action: SignalAction
    confidence: int
    horizon: str
    timestamp: datetime
    explanation: Mapping[str, Any] = field(default_factory=dict)

    @property
    def tradable(self) -> bool:
        return self.action != SignalAction.HOLD and self.confidence >= 65


@dataclass(frozen=True)
class Position:
    symbol: str
    side: TradeSide
    quantity: float
    entry_price: float
    current_price: float
    notional: float
    unrealized_pnl: float = 0.0


@dataclass(frozen=True)
class OrderIntent:
    symbol: str
    side: TradeSide
    order_type: OrderType
    quantity: float
    estimated_price: float
    strategy_id: str
    confidence: int = 0
    limit_price: float | None = None
    stop_price: float | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def notional(self) -> float:
        return abs(self.quantity * self.estimated_price)


@dataclass(frozen=True)
class RiskLimits:
    max_risk_per_trade: float = 0.01
    max_daily_drawdown: float = 0.05
    warning_daily_drawdown: float = 0.04
    max_weekly_drawdown: float = 0.10
    max_monthly_drawdown: float = 0.20
    max_open_trades: int = 5
    max_portfolio_exposure: float = 0.80
    max_single_asset_exposure: float = 0.30
    max_portfolio_beta_to_btc: float = 1.5
    max_correlation: float = 0.80
    max_funding_cost_per_day: float = 0.005
    min_live_account_usd: float = 50.0


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    adjusted_quantity: float
    reasons: tuple[str, ...] = ()
    estimated_fee: float = 0.0
    required_move_to_profit: float = 0.0


@dataclass(frozen=True)
class DataQualityResult:
    symbol: str
    exchange: str
    timestamp: datetime
    score: int
    suppressed: bool
    issues: tuple[str, ...] = ()


@dataclass(frozen=True)
class Trade:
    symbol: str
    side: TradeSide
    entry_price: float
    exit_price: float
    quantity: float
    entry_time: datetime
    exit_time: datetime
    fees: float = 0.0
    funding_cost: float = 0.0

    @property
    def gross_pnl(self) -> float:
        direction = 1.0 if self.side == TradeSide.BUY else -1.0
        return (self.exit_price - self.entry_price) * self.quantity * direction

    @property
    def net_pnl(self) -> float:
        return self.gross_pnl - self.fees - self.funding_cost


@dataclass(frozen=True)
class BacktestMetrics:
    cagr: float = 0.0
    sharpe: float = 0.0
    sortino: float = 0.0
    calmar: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    average_rr: float = 0.0
    fee_adjusted_net_pnl: float = 0.0
    fee_drag_ratio: float = 0.0
    trade_count: int = 0
