# Folder Structure

## Backend

```text
backend/
  apps/
    api/
      app/
        main.py
  packages/
    trading_core/
      trading_core/
        models.py
        phase_gates.py
    data_validation/
      data_validation/
        validator.py
    feature_engineering/
      feature_engineering/
        pipeline.py
    exchange_layer/
      exchange_layer/
        ccxt_exchange.py
    execution_engine/
      execution_engine/
        engine.py
        reconciliation.py
    risk_management/
      risk_management/
        engine.py
        correlation.py
    fee_drag/
      fee_drag/
        analyzer.py
    backtesting/
      backtesting/
        engine.py
        metrics.py
    paper_trading/
      paper_trading/
        simulator.py
    order_state/
      order_state/
        state_machine.py
    ml_pipeline/
      ml_pipeline/
        training.py
    signal_aggregation/
      signal_aggregation/
        engine.py
    portfolio_management/
      portfolio_management/
        service.py
    tax_reporting/
      tax_reporting/
        fifo.py
    compliance_logging/
      compliance_logging/
        audit.py
    alerting/
      alerting/
        router.py
  tests/
```

## Frontend

```text
frontend/
  app/
    globals.css
    layout.tsx
    page.tsx
  components/
    AppShell.tsx
    Disclaimer.tsx
    EquityCurve.tsx
    RiskMeter.tsx
    SignalTable.tsx
  lib/
    platformData.ts
```

## Infrastructure

```text
infra/
  k8s/
    base/
      api-deployment.yaml
      worker-deployment.yaml
      configmap.yaml
  helm/
    ai-trading-platform/
      Chart.yaml
      values.yaml
      templates/
```
