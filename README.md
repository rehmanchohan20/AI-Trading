# AI Trading Platform

Production-grade blueprint and Phase 1 implementation scaffold for an AI-powered cryptocurrency trading platform focused on capital preservation, risk-adjusted returns, explainability, and strict go/no-go phase gates.

This repository does not promise profits and does not provide financial advice. All trading involves risk. Past performance is not indicative of future results.

## Status

Phase 1 foundation is scaffolded first:

- Data validation and quality scoring.
- Backtesting primitives with fees, slippage, walk-forward awareness, Monte Carlo helpers, and anti-overfitting hooks.
- Paper trading simulator and parity monitoring.
- Fee-drag analysis.
- Correlation-aware risk management.
- Order state machine.
- Exchange abstraction layer skeleton using CCXT/CCXT Pro patterns.
- API, database, frontend, infrastructure, MLOps, security, and operations specifications.

Phase 2+ model training code is intentionally gated. No ML model should be promoted until the Phase 1 criteria in [docs/phase-gates.md](docs/phase-gates.md) pass on out-of-sample and paper-trading evidence.

## Minimum Account Policy

Live trading is unsupported below USD 50 because exchange minimum notional, lot-size, fee, and risk-per-trade constraints make safe sizing impractical. The user interface and API must block live enablement when the account is below the dynamically computed minimum viable threshold.

## Repository Map

- [docs/architecture.md](docs/architecture.md) - C4 context, container, and component diagrams.
- [docs/database/schema.sql](docs/database/schema.sql) - PostgreSQL/TimescaleDB schema, indexes, and partitioning notes.
- [docs/api/openapi.yaml](docs/api/openapi.yaml) - REST API specification.
- [docs/api/websocket-events.md](docs/api/websocket-events.md) - WebSocket event contract.
- [docs/ml/training-pipelines.md](docs/ml/training-pipelines.md) - Feature engineering, leakage audits, and model validation.
- [docs/ml/mlops.md](docs/ml/mlops.md) - Drift detection, retraining, versioning, and rollback.
- [docs/security/threat-model.md](docs/security/threat-model.md) - Security architecture and threat model.
- [docs/ops/runbooks.md](docs/ops/runbooks.md) - Failure-mode runbooks.
- [docs/regulatory-compliance-checklist.md](docs/regulatory-compliance-checklist.md) - Legal and compliance checklist.
- [docs/infrastructure-costs.md](docs/infrastructure-costs.md) - Cost tiers and dated source references.
- [backend/packages](backend/packages) - Phase 1 Python packages and service-level examples.
- [backend/apps/api](backend/apps/api) - FastAPI application shell.
- [frontend](frontend) - Next.js/Tailwind dashboard shell.
- [infra](infra) - Docker Compose, Kubernetes, and Helm deployment assets.

## Local Development

Python core checks can be run without exchange credentials:

```powershell
$env:PYTHONPATH = "backend/packages/trading_core;backend/packages/data_validation;backend/packages/risk_management;backend/packages/fee_drag;backend/packages/backtesting;backend/packages/paper_trading;backend/packages/order_state;backend/packages/exchange_layer;backend/packages/feature_engineering;backend/packages/ml_pipeline;backend/packages/signal_aggregation;backend/packages/portfolio_management;backend/packages/tax_reporting;backend/packages/compliance_logging;backend/packages/alerting;backend/packages/execution_engine"
python -m unittest discover backend/tests
```

The API and frontend require their declared dependencies:

```powershell
docker compose up --build
```

Do not connect live exchange keys until paper trading has passed the 30-day parity review and legal/ToS review is complete.

## Source Notes

External exchange rules, API pricing, and regulatory obligations change. The docs include a "last reviewed" marker and source links where values are time-sensitive. Treat them as configuration inputs to revalidate before production launch.
