# AI Model Training Pipelines

No ML model is trained for production promotion until Phase 1 passes. Research runs may execute in notebooks or experiments, but any model artifact remains `shadow` until gate evidence is attached.

## Feature Pipeline

1. Ingest validated market data only.
2. Build features using data available at timestamp `t`.
3. Store every feature with `source_window_start`, `source_window_end`, `timestamp`, and `version`.
4. Enforce `source_window_end <= timestamp` in both code and database checks.
5. Never recompute historical production features retroactively under the same version.
6. Recompute nightly into a new feature version when logic changes.

## Feature Groups

Temporal:

- Hour of day.
- Day of week.
- Days since last halving.
- Time since last all-time high/low.

Technical:

- EMA 8, 21, 55, 200.
- SMA 20, 50, 200.
- RSI 14.
- Stochastic RSI.
- MACD.
- Bollinger Bands.
- Keltner Channels.
- ATR 14.
- Realized volatility.
- VWAP.

Microstructure and futures:

- Buy/sell volume delta.
- Order book imbalance ratio at top 5 levels.
- 24-hour and 72-hour cumulative funding.
- Open interest rate of change.
- Long/short liquidation ratio.
- Spot/futures basis.

## Target Labels

Directional classifier:

```text
label = 1 if forward_return(horizon) > fee_threshold else 0
fee_threshold = 0.002
horizons = 15m, 1h, 4h, 24h
```

Forecasting model:

- Predict 15m, 1h, 4h, and 24h forward price.
- Output p05, p50, p95 forecast range and realized volatility estimate.

Regime detection:

- Strong Bull, Bull, Sideways, Bear, Strong Bear.
- Regime must persist for at least 4 hours before signal use.

## Leakage Prevention

Mandatory checks:

- Strict temporal train/validation/test split: 70% train, 15% validation, 15% test.
- Walk-forward windows: 180-day train, 30-day test, 7-day gap.
- No random time-series shuffling.
- Feature timestamp integrity: every feature row must prove `source_window_end <= prediction_timestamp`.
- Label shuffling audit: train the same model on shuffled labels. If shuffled-label performance is within 5% of real-label performance, treat as leakage or invalid signal.
- Point-in-time feature registry read: training and inference must use the same versioned feature definitions.

## Model Families

Directional:

- XGBoost.
- LightGBM.
- CatBoost.
- Class imbalance handled via class weights or SMOTE in research only. Production training must record the imbalance method.

Forecasting:

- LSTM.
- GRU.
- Temporal Fusion Transformer.

Regime:

- Hidden Markov Models.
- K-Means.
- Regime-switching models.

Reinforcement learning:

- OpenAI Gym-compatible environment.
- PPO primary, SAC secondary.
- Reward focuses on Sortino, drawdown penalties, fee penalties, circuit breaker penalties, and stability bonuses.
- Domain randomization covers slippage, latency, and fee rates.

## Evaluation Metrics

Report at minimum:

- Precision, recall, F1 by class.
- Directional accuracy.
- Sharpe, Sortino, Calmar.
- Maximum drawdown.
- Fee-adjusted net PnL.
- Fee drag as percent of gross PnL.
- Backtest-to-live gap.
- Drift PSI.

Accuracy alone is never sufficient for promotion.
