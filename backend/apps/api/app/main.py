from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from risk_management.engine import AccountState, RiskManagementEngine
from trading_core.models import OrderIntent, OrderType, RiskLimits, TradeSide
from trading_core.phase_gates import PhaseGateEvaluator


DISCLAIMER = (
    "This platform does not provide financial advice. All trading involves risk. "
    "Past performance is not indicative of future results."
)

app = FastAPI(
    title="AI Trading Platform API",
    version="0.1.0",
    description=DISCLAIMER,
)


class PhaseGateEvidenceRequest(BaseModel):
    sharpe: float | None = None
    max_drawdown: float | None = Field(default=None, alias="maxDrawdown")
    fee_adjusted_win_rate: float | None = Field(default=None, alias="feeAdjustedWinRate")
    trade_count: int | None = Field(default=None, alias="tradeCount")
    paper_days: int | None = Field(default=None, alias="paperDays")
    paper_parity_gap: float | None = Field(default=None, alias="paperParityGap")
    leakage_confirmed: bool | None = Field(default=None, alias="leakageConfirmed")


class OrderRiskRequest(BaseModel):
    symbol: str
    side: TradeSide
    order_type: OrderType = Field(alias="orderType")
    quantity: float
    estimated_price: float = Field(alias="estimatedPrice")
    strategy_id: str = Field(alias="strategyId")
    account_equity: float = Field(alias="accountEquity")
    daily_drawdown: float = Field(default=0.0, alias="dailyDrawdown")
    weekly_drawdown: float = Field(default=0.0, alias="weeklyDrawdown")
    monthly_drawdown: float = Field(default=0.0, alias="monthlyDrawdown")
    open_trade_count: int = Field(default=0, alias="openTradeCount")
    total_notional_exposure: float = Field(default=0.0, alias="totalNotionalExposure")


@app.get("/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/v1/disclaimer")
def disclaimer() -> dict[str, str]:
    return {"disclaimer": DISCLAIMER}


@app.post("/v1/phase-gates/phase-1/evaluate")
def evaluate_phase_1(evidence: PhaseGateEvidenceRequest) -> dict[str, Any]:
    result = PhaseGateEvaluator().evaluate_phase_1_to_2(
        sharpe=evidence.sharpe,
        max_drawdown=evidence.max_drawdown,
        fee_adjusted_win_rate=evidence.fee_adjusted_win_rate,
        trade_count=evidence.trade_count,
        paper_days=evidence.paper_days,
        paper_parity_gap=evidence.paper_parity_gap,
        leakage_confirmed=evidence.leakage_confirmed,
    )
    return {
        "passed": result.passed,
        "nextPhaseAllowed": result.next_phase_allowed,
        "failedCriteria": list(result.failed_criteria),
    }


@app.post("/v1/risk/validate-order")
def validate_order(request: OrderRiskRequest) -> dict[str, Any]:
    intent = OrderIntent(
        symbol=request.symbol,
        side=request.side,
        order_type=request.order_type,
        quantity=request.quantity,
        estimated_price=request.estimated_price,
        strategy_id=request.strategy_id,
    )
    decision = RiskManagementEngine(RiskLimits()).validate_order(
        intent,
        account=AccountState(
            equity=request.account_equity,
            daily_drawdown=request.daily_drawdown,
            weekly_drawdown=request.weekly_drawdown,
            monthly_drawdown=request.monthly_drawdown,
            open_trade_count=request.open_trade_count,
            total_notional_exposure=request.total_notional_exposure,
        ),
        open_positions=[],
    )
    return {
        "approved": decision.approved,
        "adjustedQuantity": decision.adjusted_quantity,
        "reasons": list(decision.reasons),
        "estimatedFee": decision.estimated_fee,
        "requiredMoveToProfit": decision.required_move_to_profit,
    }


@app.post("/v1/live/enable")
def enable_live_trading() -> dict[str, str]:
    raise HTTPException(
        status_code=423,
        detail=(
            "Live trading is locked until Phase 1 evidence, 30-day paper parity, "
            "exchange ToS review, and legal review are complete."
        ),
    )
