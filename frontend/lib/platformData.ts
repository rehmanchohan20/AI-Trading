export type ViewKey =
  | "dashboard"
  | "scanner"
  | "portfolio"
  | "history"
  | "performance"
  | "insights"
  | "backtesting"
  | "paper"
  | "settings"
  | "tax"
  | "admin";

export const equityCurve = [
  { day: "Mon", equity: 1000 },
  { day: "Tue", equity: 1008 },
  { day: "Wed", equity: 1002 },
  { day: "Thu", equity: 1013 },
  { day: "Fri", equity: 1009 },
  { day: "Sat", equity: 1018 },
  { day: "Sun", equity: 1015 }
];

export const signals = [
  {
    symbol: "BTC/USDT",
    action: "HOLD",
    confidence: 61,
    quality: 94,
    horizon: "4h",
    regime: "Sideways",
    reason: "Confidence below 65% threshold"
  },
  {
    symbol: "ETH/USDT",
    action: "BUY",
    confidence: 72,
    quality: 89,
    horizon: "1h",
    regime: "Bull",
    reason: "Trend aligned, size reduced by correlation cluster"
  },
  {
    symbol: "SOL/USDT",
    action: "HOLD",
    confidence: 48,
    quality: 66,
    horizon: "15m",
    regime: "High volatility",
    reason: "Data quality below 70"
  },
  {
    symbol: "BNB/USDT",
    action: "SELL",
    confidence: 69,
    quality: 84,
    horizon: "1h",
    regime: "Bear",
    reason: "Momentum weakened after funding cost adjustment"
  }
];

export const positions = [
  { symbol: "ETH/USDT", exposure: 0.124, pnl: 3.18, risk: "Low", beta: 0.72, correlation: 0.61 },
  { symbol: "BTC/USDT", exposure: 0, pnl: 0, risk: "Flat", beta: 1, correlation: 1 },
  { symbol: "SOL/USDT", exposure: 0, pnl: 0, risk: "Suppressed", beta: 1.34, correlation: 0.82 }
];

export const trades = [
  {
    id: "T-1042",
    symbol: "ETH/USDT",
    side: "BUY",
    entry: 3690.22,
    exit: 3712.4,
    pnl: 4.13,
    fees: 0.82,
    funding: 0.04,
    explanation: "EMA 8/21 aligned; ATR stop at 1.5x; no conflicting open position."
  },
  {
    id: "T-1041",
    symbol: "BTC/USDT",
    side: "BUY",
    entry: 68240.1,
    exit: 68110.6,
    pnl: -1.95,
    fees: 0.77,
    funding: 0,
    explanation: "Signal closed after confidence dropped below threshold."
  },
  {
    id: "T-1040",
    symbol: "BNB/USDT",
    side: "SELL",
    entry: 596.1,
    exit: 591.4,
    pnl: 2.61,
    fees: 0.31,
    funding: 0.02,
    explanation: "Bear regime persisted for 6 hours; fee-adjusted target reached."
  }
];

export const strategyMetrics = [
  { name: "Rule EMA/ATR", sharpe: 1.08, sortino: 1.64, drawdown: 0.118, winRate: 0.535, status: "Research" },
  { name: "Breakout Filter", sharpe: 0.74, sortino: 1.1, drawdown: 0.161, winRate: 0.49, status: "Retune" },
  { name: "Funding Avoidance", sharpe: 1.21, sortino: 1.72, drawdown: 0.104, winRate: 0.551, status: "Paper" }
];

export const gateChecks = [
  { label: "Out-of-sample Sharpe", value: "1.08", status: "Pass" },
  { label: "Max drawdown", value: "11.8%", status: "Pass" },
  { label: "Fee-adjusted win rate", value: "53.5%", status: "Pass" },
  { label: "Trade sample", value: "184 / 200", status: "Blocked" },
  { label: "Paper parity", value: "12 / 30 days", status: "Blocked" },
  { label: "Leakage audit", value: "Clean", status: "Pass" }
];

export const modelHealth = [
  { model: "Direction 1h", accuracy: "55.1%", drift: "0.11 PSI", status: "Shadow" },
  { model: "Regime HMM", accuracy: "N/A", drift: "0.07 PSI", status: "Research" },
  { model: "Sentiment Lead", accuracy: "p pending", drift: "Disabled", status: "Gated" }
];

export const alerts = [
  { priority: "High", label: "SOL data quality 66", target: "Signal suppressed" },
  { priority: "Medium", label: "Paper parity day 12", target: "Continue observation" },
  { priority: "Low", label: "Retraining clock", target: "18 days remaining" }
];

export const costs = [
  { label: "Fees today", value: "$1.24" },
  { label: "Funding today", value: "$0.08" },
  { label: "Fee drag", value: "18.6%" },
  { label: "Required move", value: "0.21%" }
];
