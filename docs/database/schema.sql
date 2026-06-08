-- PostgreSQL + TimescaleDB schema for the AI Trading Platform.
-- All timestamps are UTC. Use application-level timezone conversion only at the UI edge.

CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TYPE user_role AS ENUM ('admin', 'trader', 'read_only', 'api_only');
CREATE TYPE model_status AS ENUM ('active', 'shadow', 'retired');
CREATE TYPE order_status AS ENUM ('PENDING', 'SUBMITTED', 'OPEN', 'PARTIALLY_FILLED', 'FILLED', 'CANCELLED', 'REJECTED', 'EXPIRED');
CREATE TYPE order_type AS ENUM ('MARKET', 'LIMIT', 'STOP_LIMIT', 'OCO', 'TRAILING_STOP');
CREATE TYPE trade_side AS ENUM ('BUY', 'SELL');
CREATE TYPE tax_lot_method AS ENUM ('FIFO', 'LIFO', 'HIFO');

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  twofa_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  twofa_secret_encrypted BYTEA,
  role user_role NOT NULL DEFAULT 'trader',
  live_trading_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  legal_consent_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE api_keys (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  exchange TEXT NOT NULL,
  encrypted_key BYTEA NOT NULL,
  encrypted_secret BYTEA NOT NULL,
  permissions JSONB NOT NULL DEFAULT '{}'::jsonb,
  last_verified_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  revoked_at TIMESTAMPTZ,
  UNIQUE(user_id, exchange)
);

CREATE TABLE strategies (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  phase INTEGER NOT NULL DEFAULT 1 CHECK (phase BETWEEN 1 AND 4),
  mode TEXT NOT NULL DEFAULT 'paper' CHECK (mode IN ('backtest', 'paper', 'shadow', 'live', 'halted')),
  config JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE model_registry (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  version TEXT NOT NULL,
  training_date TIMESTAMPTZ NOT NULL,
  data_hash TEXT NOT NULL,
  feature_version TEXT NOT NULL,
  metrics_json JSONB NOT NULL,
  status model_status NOT NULL DEFAULT 'shadow',
  artifact_uri TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(name, version)
);

CREATE TABLE market_data (
  symbol TEXT NOT NULL,
  exchange TEXT NOT NULL,
  timeframe TEXT NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL,
  open NUMERIC(28, 12) NOT NULL,
  high NUMERIC(28, 12) NOT NULL,
  low NUMERIC(28, 12) NOT NULL,
  close NUMERIC(28, 12) NOT NULL,
  volume NUMERIC(28, 12) NOT NULL,
  source_latency_ms INTEGER,
  quality_score INTEGER CHECK (quality_score BETWEEN 0 AND 100),
  inserted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY(symbol, exchange, timeframe, timestamp)
);
SELECT create_hypertable('market_data', 'timestamp', if_not_exists => TRUE);

CREATE INDEX idx_market_data_symbol_time ON market_data(symbol, timeframe, timestamp DESC);
CREATE INDEX idx_market_data_exchange_time ON market_data(exchange, timestamp DESC);

CREATE TABLE order_book_snapshots (
  symbol TEXT NOT NULL,
  exchange TEXT NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL,
  bids JSONB NOT NULL,
  asks JSONB NOT NULL,
  spread_bps NUMERIC(18, 8) NOT NULL,
  inserted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY(symbol, exchange, timestamp)
);
SELECT create_hypertable('order_book_snapshots', 'timestamp', if_not_exists => TRUE);

CREATE TABLE futures_market_data (
  symbol TEXT NOT NULL,
  exchange TEXT NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL,
  open_interest NUMERIC(28, 12),
  funding_rate NUMERIC(18, 10),
  next_funding_time TIMESTAMPTZ,
  long_liquidations NUMERIC(28, 12),
  short_liquidations NUMERIC(28, 12),
  basis_bps NUMERIC(18, 8),
  PRIMARY KEY(symbol, exchange, timestamp)
);
SELECT create_hypertable('futures_market_data', 'timestamp', if_not_exists => TRUE);

CREATE TABLE data_quality_log (
  id BIGSERIAL,
  symbol TEXT NOT NULL,
  exchange TEXT NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL,
  quality_score INTEGER NOT NULL CHECK (quality_score BETWEEN 0 AND 100),
  issues_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  suppressed BOOLEAN NOT NULL DEFAULT FALSE,
  PRIMARY KEY(id, timestamp)
);
SELECT create_hypertable('data_quality_log', 'timestamp', if_not_exists => TRUE);
CREATE INDEX idx_data_quality_symbol_time ON data_quality_log(symbol, timestamp DESC);

CREATE TABLE features (
  symbol TEXT NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL,
  feature_name TEXT NOT NULL,
  value DOUBLE PRECISION NOT NULL,
  version TEXT NOT NULL,
  source_window_start TIMESTAMPTZ NOT NULL,
  source_window_end TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY(symbol, timestamp, feature_name, version),
  CHECK (source_window_end <= timestamp)
);
SELECT create_hypertable('features', 'timestamp', if_not_exists => TRUE);
CREATE INDEX idx_features_name_version_time ON features(feature_name, version, timestamp DESC);

CREATE TABLE sentiment_data (
  id BIGSERIAL,
  source TEXT NOT NULL,
  symbol TEXT NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL,
  bullish_score INTEGER NOT NULL CHECK (bullish_score BETWEEN 0 AND 100),
  bearish_score INTEGER NOT NULL CHECK (bearish_score BETWEEN 0 AND 100),
  fear INTEGER NOT NULL CHECK (fear BETWEEN 0 AND 100),
  greed INTEGER NOT NULL CHECK (greed BETWEEN 0 AND 100),
  momentum INTEGER NOT NULL CHECK (momentum BETWEEN 0 AND 100),
  composite_sentiment INTEGER NOT NULL CHECK (composite_sentiment BETWEEN 0 AND 100),
  bot_score INTEGER CHECK (bot_score BETWEEN 0 AND 100),
  raw_text_hash TEXT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  PRIMARY KEY(id, timestamp)
);
SELECT create_hypertable('sentiment_data', 'timestamp', if_not_exists => TRUE);
CREATE INDEX idx_sentiment_symbol_time ON sentiment_data(symbol, timestamp DESC);

CREATE TABLE predictions (
  id UUID DEFAULT gen_random_uuid(),
  model_id UUID NOT NULL REFERENCES model_registry(id),
  symbol TEXT NOT NULL,
  horizon TEXT NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL,
  buy_probability NUMERIC(8, 6) NOT NULL,
  sell_probability NUMERIC(8, 6) NOT NULL,
  hold_probability NUMERIC(8, 6) NOT NULL,
  forecast_price NUMERIC(28, 12),
  forecast_p05 NUMERIC(28, 12),
  forecast_p95 NUMERIC(28, 12),
  confidence INTEGER NOT NULL CHECK (confidence BETWEEN 0 AND 100),
  regime TEXT,
  feature_version TEXT NOT NULL,
  PRIMARY KEY(id, timestamp)
);
SELECT create_hypertable('predictions', 'timestamp', if_not_exists => TRUE);
CREATE INDEX idx_predictions_symbol_time ON predictions(symbol, horizon, timestamp DESC);

CREATE TABLE signals (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  strategy_id UUID REFERENCES strategies(id) ON DELETE SET NULL,
  symbol TEXT NOT NULL,
  side trade_side,
  action TEXT NOT NULL CHECK (action IN ('BUY', 'SELL', 'HOLD')),
  horizon TEXT NOT NULL,
  confidence INTEGER NOT NULL CHECK (confidence BETWEEN 0 AND 100),
  explanation_json JSONB NOT NULL,
  quality_score INTEGER NOT NULL CHECK (quality_score BETWEEN 0 AND 100),
  approved_for_execution BOOLEAN NOT NULL DEFAULT FALSE,
  reject_reason TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_signals_strategy_time ON signals(strategy_id, created_at DESC);

CREATE TABLE trades (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  strategy_id UUID REFERENCES strategies(id) ON DELETE SET NULL,
  symbol TEXT NOT NULL,
  side trade_side NOT NULL,
  entry_price NUMERIC(28, 12),
  exit_price NUMERIC(28, 12),
  quantity NUMERIC(28, 12) NOT NULL,
  pnl NUMERIC(28, 12) DEFAULT 0,
  realized_pnl NUMERIC(28, 12) DEFAULT 0,
  unrealized_pnl NUMERIC(28, 12) DEFAULT 0,
  fees NUMERIC(28, 12) DEFAULT 0,
  funding_cost NUMERIC(28, 12) DEFAULT 0,
  entry_time TIMESTAMPTZ,
  exit_time TIMESTAMPTZ,
  signal_id UUID REFERENCES signals(id) ON DELETE SET NULL,
  explanation_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_trades_user_time ON trades(user_id, created_at DESC);
CREATE INDEX idx_trades_strategy_time ON trades(strategy_id, created_at DESC);

CREATE TABLE orders (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  trade_id UUID REFERENCES trades(id) ON DELETE SET NULL,
  signal_id UUID REFERENCES signals(id) ON DELETE SET NULL,
  exchange TEXT NOT NULL,
  exchange_order_id TEXT,
  status order_status NOT NULL DEFAULT 'PENDING',
  type order_type NOT NULL,
  symbol TEXT NOT NULL,
  side trade_side NOT NULL,
  requested_price NUMERIC(28, 12),
  requested_quantity NUMERIC(28, 12) NOT NULL,
  fill_price NUMERIC(28, 12),
  fill_quantity NUMERIC(28, 12) DEFAULT 0,
  average_fill_price NUMERIC(28, 12),
  duplicate_hash TEXT NOT NULL,
  latency_ms INTEGER,
  reject_reason TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(duplicate_hash)
);
CREATE INDEX idx_orders_status_created ON orders(status, created_at DESC);
CREATE INDEX idx_orders_exchange_order_id ON orders(exchange, exchange_order_id);

CREATE TABLE performance_metrics (
  strategy_id UUID NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  date DATE NOT NULL,
  sharpe DOUBLE PRECISION,
  sortino DOUBLE PRECISION,
  calmar DOUBLE PRECISION,
  drawdown DOUBLE PRECISION,
  win_rate DOUBLE PRECISION,
  profit_factor DOUBLE PRECISION,
  pnl NUMERIC(28, 12),
  fees NUMERIC(28, 12),
  funding_cost NUMERIC(28, 12),
  trade_count INTEGER NOT NULL DEFAULT 0,
  metrics_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  PRIMARY KEY(strategy_id, date)
);

CREATE TABLE phase_gate_results (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  strategy_id UUID NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  from_phase INTEGER NOT NULL,
  to_phase INTEGER NOT NULL,
  passed BOOLEAN NOT NULL,
  criteria_json JSONB NOT NULL,
  evidence_uri TEXT,
  reviewed_by UUID REFERENCES users(id) ON DELETE SET NULL,
  reviewed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE tax_lots (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  symbol TEXT NOT NULL,
  quantity NUMERIC(28, 12) NOT NULL,
  cost_basis NUMERIC(28, 12) NOT NULL,
  acquisition_date TIMESTAMPTZ NOT NULL,
  disposal_date TIMESTAMPTZ,
  method tax_lot_method NOT NULL DEFAULT 'FIFO',
  trade_id UUID REFERENCES trades(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_tax_lots_user_symbol ON tax_lots(user_id, symbol, acquisition_date);

CREATE TABLE audit_logs (
  id BIGSERIAL,
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  action TEXT NOT NULL,
  resource TEXT NOT NULL,
  resource_id TEXT,
  timestamp TIMESTAMPTZ NOT NULL DEFAULT now(),
  ip_address INET,
  result TEXT NOT NULL,
  trace_id TEXT,
  details JSONB NOT NULL DEFAULT '{}'::jsonb,
  PRIMARY KEY(id, timestamp)
);
SELECT create_hypertable('audit_logs', 'timestamp', if_not_exists => TRUE);
CREATE INDEX idx_audit_user_time ON audit_logs(user_id, timestamp DESC);
CREATE INDEX idx_audit_action_time ON audit_logs(action, timestamp DESC);

-- Retention and compression strategy.
-- Raw tick/order book data: retain 90 days in hot storage, then archive to object storage.
-- OHLCV market_data: retained indefinitely with Timescale compression after 30 days.
-- Audit logs: retain at least 7 years or longer if jurisdiction requires.

ALTER TABLE market_data SET (
  timescaledb.compress,
  timescaledb.compress_segmentby = 'symbol,exchange,timeframe'
);
SELECT add_compression_policy('market_data', INTERVAL '30 days', if_not_exists => TRUE);

ALTER TABLE order_book_snapshots SET (
  timescaledb.compress,
  timescaledb.compress_segmentby = 'symbol,exchange'
);
SELECT add_retention_policy('order_book_snapshots', INTERVAL '90 days', if_not_exists => TRUE);

ALTER TABLE audit_logs SET (
  timescaledb.compress,
  timescaledb.compress_segmentby = 'user_id,action'
);
SELECT add_compression_policy('audit_logs', INTERVAL '30 days', if_not_exists => TRUE);
