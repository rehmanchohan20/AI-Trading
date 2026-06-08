# Operational Runbooks

Every runbook creates an audit log event and operator alert.

## Exchange API Key Expired

Detection:

- Exchange returns repeated 401/permission errors.

Action:

1. Suspend trading for affected key.
2. Cancel pending orders if authentication still allows cancellation.
3. Notify user to rotate key.
4. Mark API key `last_verified_at` as stale.
5. Resume only after permission validation passes.

## Exchange in Maintenance

Detection:

- Exchange status endpoint or repeated maintenance error code.

Action:

1. Halt new signals for affected exchange.
2. Reconcile all open orders and positions.
3. If positions can be closed safely, close according to risk policy.
4. Fail over to secondary exchange only when symbol liquidity, filters, and account permissions are valid.
5. Notify operators and affected users.

## Network Partition

Detection:

- Missed WebSocket heartbeats.
- REST health checks fail.
- Order updates stale for more than 60 seconds.

Action:

1. Treat OPEN orders as unknown.
2. Stop submitting new orders.
3. Reconnect with exponential backoff from 1s to 60s.
4. On reconnect, fetch open orders and positions.
5. Reconcile internal ledger before new orders are allowed.

## Database Failure Mid-Trade

Detection:

- PostgreSQL write failure during order lifecycle.

Action:

1. Write last known order state to Redis fallback.
2. Halt new trading.
3. Keep exchange reconciliation running if safe.
4. Restore database.
5. Replay Redis fallback records into audit/orders tables.
6. Resume only after ledger and exchange positions match.

## Model Serving Failure

Detection:

- Prediction service health failure or latency SLO breach.

Action:

1. Stop using affected model.
2. Fall back to previous active model if registered and healthy.
3. If no fallback exists, all signals become HOLD.
4. Notify engineering.
5. Record rollback or hold event.

## Runaway Trading

Detection:

- Trade count exceeds 3x trailing daily average.
- Duplicate order hash violations.
- Abnormally high fee drag.

Action:

1. Activate strategy halt.
2. Cancel pending orders.
3. Reconcile positions.
4. Page on-call.
5. Require manual review before reactivation.

## Daily Drawdown Circuit Breaker

Detection:

- Drawdown >= 4%: warning threshold.
- Drawdown >= 5%: hard halt threshold.

Action at 4%:

1. Reduce all position sizes by 50%.
2. Suppress new leverage increases.
3. Notify user and operators.

Action at 5%:

1. Cancel all pending orders.
2. Close open positions at market if liquidity and exchange status allow.
3. Halt live trading for 24 hours.
4. Require postmortem before re-enable.

## PnL Reconciliation Breach

Detection:

- Internal realized PnL differs from exchange trade history by more than USD 0.10 or 0.1%.

Action:

1. Halt new trades.
2. Export internal ledger and exchange fills.
3. Identify missing fills, fee mismatch, or funding mismatch.
4. Correct ledger through auditable adjustment entries only.
5. Resume after difference is below threshold.

## Backup and Restore

Targets:

- RTO: less than 1 hour.
- RPO: less than 1 hour.

Schedule:

- PostgreSQL daily full backup.
- PostgreSQL hourly incremental backup.
- Model artifacts versioned in object storage.
- Retention: 30 days hot backups; longer archive if required by jurisdiction.

Quarterly drill:

1. Restore database to isolated environment.
2. Validate schema, row counts, market data windows, audit samples.
3. Restore model registry and artifacts.
4. Run reconciliation tests.
