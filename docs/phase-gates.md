# Phase Gates

All production capabilities are gated. A service may be deployed in development or shadow mode before its phase, but it must not control live capital until its gate passes.

## Phase 1 - Foundation

Scope:

- Data collection.
- Data validation and quality scoring.
- Backtesting engine.
- Paper trading simulator.
- Fee-drag analysis.
- Correlation-aware risk management.
- Basic rule-based strategies.
- Order state machine.

Gate to Phase 2:

| Criterion | Required |
| --- | --- |
| Out-of-sample Sharpe Ratio | > 1.0 |
| Maximum drawdown after fees and slippage | < 15% |
| Fee-adjusted win rate | > 52% |
| Trade sample size | >= 200 trades |
| Paper trading parity | Paper metrics within 25% of backtest metrics over 30 consecutive days |
| Leakage audit | Zero data leakage confirmed |

Decision:

- PASS: Phase 2 model development may begin.
- FAIL: Strategy remains in research/paper mode. Retune data quality, strategy rules, fee model, or risk limits.

## Phase 2 - Machine Learning Layer

Scope:

- Feature engineering.
- XGBoost, LightGBM, CatBoost directional models.
- LSTM, GRU, and Temporal Fusion Transformer forecasting models.
- Model validation, leakage audits, and experiment tracking.

Gate to Phase 3:

| Criterion | Required |
| --- | --- |
| Forward-test Sharpe | > 0.8 for 60 days |
| Live directional accuracy | > 54% |
| Backtest-to-live performance gap | < 30% |
| Drift | No active model drift over trailing 30 days |

## Phase 3 - Advanced AI and Sentiment

Scope:

- Transformer sentiment models.
- Reinforcement learning agent.
- Signal aggregation engine.
- Lead/lag and statistical validation of sentiment sources.

Gate to Phase 4:

| Criterion | Required |
| --- | --- |
| Live minimum-size trading | 60 days without emergency circuit breaker trigger |
| Correlation-adjusted portfolio Sharpe | > 1.2 |
| Sentiment lead over price | p < 0.05 across 6 months |

## Phase 4 - Full Platform

Scope:

- Complete dashboard.
- Alerting system.
- User management.
- Multi-exchange support.
- MLOps pipeline.
- Production operations and compliance controls.

## Default Fail-Closed Rules

- If data quality score is below 70, suppress AI signals.
- If daily drawdown reaches 4%, reduce position sizes by 50%.
- If daily drawdown reaches 5%, close all positions and halt trading for 24 hours.
- If exchange API errors persist for more than 60 seconds, cancel pending orders and notify operators.
- If account equity is below the dynamically computed minimum viable account size, disable live trading.
- If model, feature, or data lineage is missing, hold.
