from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN
from typing import Any, AsyncIterator, Mapping

from trading_core.models import OrderIntent


class ExchangeOrderRejected(ValueError):
    pass


class LatencyBudgetExceeded(TimeoutError):
    pass


@dataclass(frozen=True)
class ExchangeFilterSet:
    min_notional: Decimal
    min_quantity: Decimal
    max_quantity: Decimal
    step_size: Decimal
    tick_size: Decimal
    max_leverage: Decimal | None = None

    @classmethod
    def from_ccxt_market(cls, market: Mapping[str, Any]) -> "ExchangeFilterSet":
        limits = market.get("limits", {})
        amount = limits.get("amount", {})
        cost = limits.get("cost", {})
        precision = market.get("precision", {})
        return cls(
            min_notional=Decimal(str(cost.get("min", "0"))),
            min_quantity=Decimal(str(amount.get("min", "0"))),
            max_quantity=Decimal(str(amount.get("max", "999999999"))),
            step_size=Decimal(str(precision.get("amount", "0.00000001"))),
            tick_size=Decimal(str(precision.get("price", "0.00000001"))),
            max_leverage=Decimal(str(limits.get("leverage", {}).get("max"))) if limits.get("leverage", {}).get("max") else None,
        )

    def validate(self, intent: OrderIntent) -> OrderIntent:
        quantity = Decimal(str(intent.quantity))
        price = Decimal(str(intent.limit_price or intent.estimated_price))
        notional = quantity * price

        if notional < self.min_notional:
            raise ExchangeOrderRejected("order_notional_below_exchange_minimum")
        if quantity < self.min_quantity:
            raise ExchangeOrderRejected("quantity_below_exchange_minimum")
        if quantity > self.max_quantity:
            raise ExchangeOrderRejected("quantity_above_exchange_maximum")
        if self.step_size > 0 and quantity != self._round_down(quantity, self.step_size):
            raise ExchangeOrderRejected("quantity_does_not_match_lot_step")
        if self.tick_size > 0 and price != self._round_down(price, self.tick_size):
            raise ExchangeOrderRejected("price_does_not_match_tick_size")
        return intent

    def normalize_quantity(self, quantity: float) -> Decimal:
        return self._round_down(Decimal(str(quantity)), self.step_size)

    def normalize_price(self, price: float) -> Decimal:
        return self._round_down(Decimal(str(price)), self.tick_size)

    def _round_down(self, value: Decimal, quantum: Decimal) -> Decimal:
        if quantum <= 0:
            return value
        return (value / quantum).to_integral_value(rounding=ROUND_DOWN) * quantum


class CcxtExchangeAdapter:
    """Unified exchange adapter.

    The execution engine should depend on this adapter contract, not on Binance,
    Bybit, or any exchange-specific SDK directly.
    """

    def __init__(
        self,
        *,
        exchange_id: str,
        api_key: str | None = None,
        api_secret: str | None = None,
        sandbox: bool = True,
        latency_budget_ms: int = 500,
    ) -> None:
        self.exchange_id = exchange_id
        self.api_key = api_key
        self.api_secret = api_secret
        self.sandbox = sandbox
        self.latency_budget_ms = latency_budget_ms
        self._exchange: Any | None = None

    async def connect(self) -> None:
        ccxtpro = self._import_ccxt_pro()
        exchange_class = getattr(ccxtpro, self.exchange_id)
        self._exchange = exchange_class(
            {
                "apiKey": self.api_key,
                "secret": self.api_secret,
                "enableRateLimit": True,
                "options": {
                    "adjustForTimeDifference": True,
                    "defaultType": "spot",
                },
            }
        )
        if self.sandbox and hasattr(self._exchange, "set_sandbox_mode"):
            self._exchange.set_sandbox_mode(True)
        await self._exchange.load_markets()

    async def close(self) -> None:
        if self._exchange and hasattr(self._exchange, "close"):
            await self._exchange.close()

    async def filter_for_symbol(self, symbol: str) -> ExchangeFilterSet:
        exchange = self._require_exchange()
        market = exchange.market(symbol)
        return ExchangeFilterSet.from_ccxt_market(market)

    async def create_order(self, intent: OrderIntent, *, params: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        exchange = self._require_exchange()
        filters = await self.filter_for_symbol(intent.symbol)
        filters.validate(intent)
        started = time.perf_counter()
        response = await exchange.create_order(
            intent.symbol,
            intent.order_type.value.lower(),
            intent.side.value.lower(),
            intent.quantity,
            intent.limit_price,
            dict(params or {}),
        )
        latency_ms = (time.perf_counter() - started) * 1000
        if latency_ms > self.latency_budget_ms:
            raise LatencyBudgetExceeded(f"order placement latency {latency_ms:.1f}ms exceeds budget")
        return response

    async def watch_ohlcv(self, symbol: str, timeframe: str) -> AsyncIterator[Any]:
        exchange = self._require_exchange()
        async for item in self._watch_with_backoff(lambda: exchange.watch_ohlcv(symbol, timeframe)):
            yield item

    async def watch_order_book(self, symbol: str, limit: int = 20) -> AsyncIterator[Any]:
        exchange = self._require_exchange()
        async for item in self._watch_with_backoff(lambda: exchange.watch_order_book(symbol, limit)):
            yield item

    async def heartbeat(self) -> bool:
        exchange = self._require_exchange()
        try:
            await exchange.fetch_time()
            return True
        except Exception:
            return False

    async def _watch_with_backoff(self, call: Any) -> AsyncIterator[Any]:
        delay = 1
        while True:
            try:
                yield await call()
                delay = 1
            except asyncio.CancelledError:
                raise
            except Exception:
                await asyncio.sleep(delay)
                delay = min(delay * 2, 60)

    def _require_exchange(self) -> Any:
        if self._exchange is None:
            raise RuntimeError("exchange adapter is not connected")
        return self._exchange

    def _import_ccxt_pro(self) -> Any:
        try:
            import ccxt.pro as ccxtpro  # type: ignore

            return ccxtpro
        except ImportError as exc:
            raise RuntimeError("ccxt.pro is required for WebSocket exchange access") from exc
