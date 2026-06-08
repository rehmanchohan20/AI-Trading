# Architecture

The platform is modular, versioned, observable, and phase-gated. The execution path fails closed: no order can be submitted unless data quality, signal confidence, exchange filters, risk limits, order state, and audit logging all pass.

## C4 Context

```mermaid
C4Context
title AI Trading Platform - System Context
Person(retail, "Retail Investor", "Small account user, USD 50 to USD 1,000+")
Person(admin, "Admin/Ops", "Monitors health, overrides risk, approves model promotion")
System(platform, "AI Trading Platform", "Phase-gated trading, paper trading, explainable signals, risk controls")
System_Ext(binance, "Binance Spot/Futures", "Market data, account data, orders")
System_Ext(bybit, "Bybit", "Market data, account data, orders")
System_Ext(coingecko, "CoinGecko", "Reference prices and market cap data")
System_Ext(sentiment, "Sentiment Sources", "X API, Reddit, Telegram Bot API, news APIs")
System_Ext(vault, "Secrets Manager", "Vault or AWS Secrets Manager")
System_Ext(notify, "Notification Providers", "Email, Telegram Bot, Firebase, Discord")
System_Ext(legal, "Legal/Compliance Review", "Regulatory and ToS approval before public launch")

Rel(retail, platform, "Uses dashboard, paper trading, live controls")
Rel(admin, platform, "Reviews gates, health, alerts, model releases")
Rel(platform, binance, "CCXT/CCXT Pro REST and WebSocket")
Rel(platform, bybit, "CCXT/CCXT Pro REST and WebSocket")
Rel(platform, coingecko, "REST/WebSocket reference data")
Rel(platform, sentiment, "Validated sentiment feeds")
Rel(platform, vault, "Fetches encrypted secrets")
Rel(platform, notify, "Sends alerts")
Rel(platform, legal, "Requires launch approval")
```

## C4 Container

```mermaid
C4Container
title AI Trading Platform - Containers
Person(user, "User")
System_Boundary(platform, "AI Trading Platform") {
  Container(web, "User Dashboard", "Next.js, TypeScript, Tailwind", "Risk-aware dashboard, paper trading, settings, tax reports")
  Container(api, "API Gateway", "FastAPI", "REST, WebSocket, auth, RBAC, audit hooks")
  Container(data, "Data Collection Service", "Python", "Exchange WebSockets, REST backfill, retention tiers")
  Container(quality, "Data Validation Service", "Python", "Dead-feed checks, anomaly filters, reconciliation, quality score")
  Container(features, "Feature Engineering Service", "Python", "Point-in-time features and feature registry")
  Container(pred, "AI Prediction Service", "Python", "Phase-gated model inference")
  Container(sent, "Sentiment Service", "Python", "Bot-filtered sentiment with lead/lag validation")
  Container(signals, "Signal Aggregation Engine", "Python", "Composite BUY/SELL/HOLD confidence")
  Container(risk, "Risk Management Engine", "Python", "Half-Kelly, ATR sizing, correlation risk, limits")
  Container(exec, "Trade Execution Engine", "Python", "Order validation, latency budget, failover")
  Container(order, "Order State Machine", "Python", "Order lifecycle and reconciliation")
  Container(backtest, "Backtesting Engine", "Python", "Walk-forward, fees, slippage, funding, anti-overfitting")
  Container(paper, "Paper Trading Simulator", "Python", "Latency, fills, fee model, parity monitor")
  Container(mlops, "MLOps Pipeline", "MLflow, Feast/custom", "Training, drift, shadow tests, rollback")
  Container(monitor, "Monitoring and Alerting", "Prometheus/Grafana", "Health, latency, drift, drawdown alerts")
  ContainerDb(pg, "PostgreSQL + TimescaleDB", "SQL", "Users, orders, trades, market data, audit, metrics")
  ContainerDb(redis, "Redis", "Cache", "Signals, sessions, rate limits, DB fallback state")
}
System_Ext(exchanges, "Exchanges")
System_Ext(apis, "External APIs")
System_Ext(vault, "Secrets Manager")
Rel(user, web, "HTTPS")
Rel(web, api, "REST/WebSocket")
Rel(api, pg, "SQL")
Rel(api, redis, "Cache/session")
Rel(data, exchanges, "WebSocket/REST via CCXT")
Rel(data, quality, "Raw market events")
Rel(quality, features, "Validated market data")
Rel(features, pred, "Point-in-time features")
Rel(pred, signals, "Model probabilities")
Rel(sent, signals, "Validated sentiment index")
Rel(signals, risk, "Candidate signal")
Rel(risk, exec, "Approved order intent")
Rel(exec, order, "Submit/track order")
Rel(order, exchanges, "Orders and reconciliation")
Rel(exec, vault, "Exchange credentials")
Rel(paper, pg, "Paper orders/trades")
Rel(backtest, pg, "Historical data and metrics")
Rel(mlops, pred, "Model registry and deployment")
Rel(monitor, api, "Metrics and alerts")
```

## C4 Component - Trading Decision Path

```mermaid
C4Component
title Trading Decision Components
Container_Boundary(decision, "Signal to Execution Path") {
  Component(feed, "Market Feed Adapter", "CCXT Pro", "Streams OHLCV, trades, order books, funding, OI")
  Component(validate, "Quality Scorer", "Python", "Returns 0-100 quality score and suppress flags")
  Component(feature, "Feature Builder", "Python", "Computes t-only technical, temporal, volume, and futures features")
  Component(model, "Model Ensemble", "Python", "Directional probabilities and forecast ranges")
  Component(aggregate, "Signal Aggregator", "Python", "Dynamic weights, confidence threshold")
  Component(explain, "Explanation Builder", "Python", "Human-readable factor and risk explanation")
  Component(riskcheck, "Risk Check Pipeline", "Python", "Kelly, ATR, correlation, exposure, drawdown, funding")
  Component(filters, "Exchange Filter Enforcer", "Python/CCXT", "Min notional, lot size, tick size, leverage, margin mode")
  Component(orderfsm, "Order State Machine", "Python", "PENDING -> SUBMITTED -> OPEN -> PARTIALLY_FILLED -> terminal")
  Component(audit, "Compliance Logger", "Python", "Immutable action/event record")
}
Rel(feed, validate, "Raw data")
Rel(validate, feature, "Valid data only")
Rel(feature, model, "Point-in-time features")
Rel(model, aggregate, "Probabilities")
Rel(aggregate, explain, "Approved signal context")
Rel(explain, riskcheck, "Signal plus explanation")
Rel(riskcheck, filters, "Sized order intent")
Rel(filters, orderfsm, "Validated order")
Rel(orderfsm, audit, "Order events")
```

## Service Boundaries

| Service | Owns | Must Not Own |
| --- | --- | --- |
| Data Collection | Exchange streams, REST backfill, raw retention | Trading decisions |
| Data Validation | Quality scoring, anomaly quarantine | Feature generation beyond validation metadata |
| Feature Engineering | Point-in-time features, feature registry | Target labels with future data in inference |
| Prediction | Model inference and model metadata | Order placement |
| Signal Aggregation | Final signal, confidence, explanation inputs | Position sizing |
| Risk Management | Sizing, limits, correlation, circuit breakers | Exchange credentials |
| Execution | Exchange abstraction, latency budget, failover | Strategy logic |
| Order State | Order lifecycle, reconciliation | Signal generation |
| Compliance Logger | Audit trails and retention | Editing historical audit entries |

## Observability

- Every service exposes `/health`, `/ready`, `/metrics`.
- Trace IDs flow from signal creation through order lifecycle and audit logs.
- Every rejected signal records a reject reason, not just a boolean.
- Metrics include data quality score, model confidence, order latency, realized fee drag, funding cost, drawdown, and paper/live parity.
