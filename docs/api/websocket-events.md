# WebSocket Events

The API publishes authenticated WebSocket streams from `/v1/ws`. Every event contains `event`, `version`, `timestamp`, and `traceId`.

## Envelope

```json
{
  "event": "signal.created",
  "version": "1.0",
  "timestamp": "2026-06-08T00:00:00Z",
  "traceId": "01JZ...",
  "payload": {}
}
```

## Client Subscriptions

```json
{
  "type": "subscribe",
  "channels": [
    "signals:BTC/USDT",
    "orders",
    "portfolio",
    "risk",
    "alerts"
  ]
}
```

## Events

### `market.quality.updated`

```json
{
  "event": "market.quality.updated",
  "payload": {
    "symbol": "BTC/USDT",
    "exchange": "binance_spot",
    "qualityScore": 92,
    "suppressed": false,
    "issues": []
  }
}
```

### `signal.created`

```json
{
  "event": "signal.created",
  "payload": {
    "signalId": "uuid",
    "symbol": "BTC/USDT",
    "action": "BUY",
    "confidence": 83,
    "horizon": "4h",
    "explanation": {
      "trend": "EMA stack aligned",
      "risk": "Position capped at 1.0% equity"
    },
    "approvedForExecution": false,
    "rejectReason": null
  }
}
```

### `risk.decision`

```json
{
  "event": "risk.decision",
  "payload": {
    "signalId": "uuid",
    "approved": true,
    "adjustedQuantity": 0.0012,
    "estimatedFee": 0.87,
    "requiredMoveToProfit": 0.0021,
    "reasons": []
  }
}
```

### `order.state.changed`

```json
{
  "event": "order.state.changed",
  "payload": {
    "orderId": "uuid",
    "exchange": "binance_spot",
    "symbol": "BTC/USDT",
    "from": "OPEN",
    "to": "PARTIALLY_FILLED",
    "fillQuantity": 0.0008,
    "averageFillPrice": 43250.12
  }
}
```

### `portfolio.updated`

```json
{
  "event": "portfolio.updated",
  "payload": {
    "equity": 965.42,
    "realizedPnl": 12.30,
    "unrealizedPnl": -3.18,
    "dailyDrawdown": 0.012,
    "feeCostToday": 1.24,
    "fundingCostToday": 0.08
  }
}
```

### `alert.raised`

```json
{
  "event": "alert.raised",
  "payload": {
    "priority": "critical",
    "type": "DAILY_DRAWDOWN_5",
    "message": "Circuit breaker active for 24 hours",
    "requiresAck": true
  }
}
```

## Heartbeats

Server heartbeats are sent every 30 seconds:

```json
{
  "event": "heartbeat",
  "payload": {
    "serverTime": "2026-06-08T00:00:00Z"
  }
}
```

The client should reconnect with exponential backoff after missed heartbeats. The server may close idle authenticated sockets after 90 seconds without a client pong.
