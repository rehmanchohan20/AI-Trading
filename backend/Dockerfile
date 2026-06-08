FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/packages/trading_core:/app/packages/data_validation:/app/packages/risk_management:/app/packages/fee_drag:/app/packages/backtesting:/app/packages/paper_trading:/app/packages/order_state:/app/packages/exchange_layer:/app/packages/feature_engineering:/app/packages/ml_pipeline:/app/packages/signal_aggregation:/app/packages/portfolio_management:/app/packages/tax_reporting:/app/packages/compliance_logging:/app/packages/alerting:/app/packages/execution_engine

WORKDIR /app

COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY backend /app

CMD ["uvicorn", "apps.api.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
