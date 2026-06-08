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
    reason: "Confidence below live threshold"
  },
  {
    symbol: "ETH/USDT",
    action: "BUY",
    confidence: 72,
    quality: 89,
    reason: "Trend aligned, correlation cluster reduced"
  },
  {
    symbol: "SOL/USDT",
    action: "HOLD",
    confidence: 48,
    quality: 66,
    reason: "Data quality below 70"
  }
];

export const positions = [
  { symbol: "ETH/USDT", exposure: "12.4%", pnl: "+$3.18", risk: "Low" },
  { symbol: "BTC/USDT", exposure: "0.0%", pnl: "$0.00", risk: "Flat" }
];
