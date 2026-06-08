# MLOps Pipeline

## Experiment Tracking

- MLflow logs every training run.
- Required tags: model family, symbol universe, horizon, feature version, data hash, code commit, training date, gate phase.
- Required artifacts: model, feature list, metrics JSON, leakage audit report, walk-forward report, confusion matrix, calibration plot.

## Model Registry

Model statuses:

- `shadow`: may score live data but cannot trade.
- `active`: may participate in signal aggregation after gates pass.
- `retired`: available for audit and rollback history only.

Each deployed model has:

- Version.
- Training date.
- Training data hash.
- Feature version.
- Performance metrics.
- Approval record.

## Drift Detection

Daily checks:

- Population Stability Index (PSI) for prediction distribution.
- Feature distribution drift.
- Directional accuracy drop against realized labels.
- Confidence calibration drift.

Alerts:

- PSI > 0.2.
- Accuracy drop > 5%.
- Seven consecutive days of declining accuracy.
- Backtest/live gap > 30%.

## Retraining Triggers

Retrain when any of the following occur:

- Drift detected.
- 30 days since last retrain.
- Live directional accuracy drops more than 5%.
- New exchange rule/filter version changes sizing behavior.

## Shadow Testing and Promotion

1. Train candidate model.
2. Run leakage audit.
3. Run walk-forward validation.
4. Register as `shadow`.
5. Shadow-trade for 14 days.
6. Compare to active model and paper baseline.
7. Promote only if phase gate and human approval pass.

## Rollback

Rollback target time: less than 5 minutes.

Rollback steps:

1. Mark active model as `retired`.
2. Promote previous approved model to `active`.
3. Flush prediction cache.
4. Record audit event.
5. Notify operators and users if live trading was affected.

## CI/CD Controls

- Unit tests for feature windows, leakage checks, risk sizing, fee model, and order states.
- Integration tests with exchange sandbox/testnet only.
- Build images with immutable tags.
- No production deploy without passing tests and manual gate approval.
