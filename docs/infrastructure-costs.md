# Infrastructure and API Costs

Last reviewed: 2026-06-08.

External pricing and exchange rules change frequently. Values below are planning estimates and must be revalidated before launch.

## Cloud Infrastructure Tiers

| Scale | Setup | Estimated Monthly Cost |
| --- | --- | ---: |
| Development | Single VM, local Postgres/Redis, local MLflow | USD 20-50 |
| Small, 1-10 users | 2 VMs, managed Postgres, Redis, basic monitoring | USD 150-300 |
| Medium, 10-100 users | Kubernetes, managed Postgres/Timescale, Redis, object storage, monitoring | USD 500-1,200 |
| Large, 100+ users | Full Kubernetes, CDN, autoscaling, dedicated ML nodes, higher observability retention | USD 2,000-5,000+ |

## API and Data Costs

| Provider | Planning Assumption | Notes |
| --- | ---: | --- |
| Exchange APIs | USD 0 | Free but rate-limited; higher tiers or colocated infrastructure may add costs |
| CoinGecko | USD 35-499+/month | Pricing page showed Basic USD 35/mo billed yearly, Analyst USD 129/mo billed yearly, Lite USD 499/mo billed yearly |
| X API | Usage-based | X states pay-per-usage pricing with no subscription commitment on its current API intro page |
| CryptoPanic/news | Free to paid | Depends on endpoint and volume |
| Telegram Bot API | USD 0 | Must review ToS and consent boundaries |
| Reddit API/PRAW | Usually free for modest use | Must confirm current Reddit API terms before production use |

Minimum viable production data budget is likely USD 250-300/month if paid reference pricing and social/news APIs are required.

## Exchange Rule Sources

- Binance Spot filters define price, lot size, and minimum notional rules via `PRICE_FILTER`, `LOT_SIZE`, `MIN_NOTIONAL`, and `NOTIONAL`.
- Bybit API includes position endpoints for leverage, cross/isolated margin, and position mode.
- CCXT/CCXT Pro provides unified exchange APIs and WebSocket support, but production latency and rate-limit behavior must be tested per exchange.

## Source Links

- Binance Spot filters: https://github.com/binance/binance-spot-api-docs/blob/master/filters.md
- Bybit V5 position API: https://bybit-exchange.github.io/docs/api-explorer/v5/position/position
- CCXT Pro manual: https://github.com/ccxt/ccxt/wiki/ccxt.pro.manual
- CoinGecko API pricing: https://www.coingecko.com/en/api/pricing
- X API introduction/pricing posture: https://docs.x.com/x-api/introduction
- FinCEN virtual currency guidance release: https://www.fincen.gov/news/news-releases/fincen-issues-guidance-virtual-currencies-and-regulatory-responsibilities
- CFTC virtual currency trading risks: https://www.cftc.gov/LearnAndProtect/AdvisoriesAndArticles/understand_risks_of_virtual_currency.html
- SEC crypto asset transactions: https://www.sec.gov/resources-small-businesses/capital-raising-building-blocks/transactions-involving-crypto-assets
