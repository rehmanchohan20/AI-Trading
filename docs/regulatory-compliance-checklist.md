# Regulatory Compliance Checklist

This repository is a software tool scaffold, not legal advice. Conduct jurisdiction-specific legal review before any public launch or live-trading offering.

## Required Disclosures

Display prominently on onboarding, dashboard, trade confirmation, and settings:

> This platform does not provide financial advice. All trading involves risk. Past performance is not indicative of future results.

Additional UI rules:

- Never promise profits.
- Show uncertainty at every decision point.
- Show estimated fees, slippage, funding costs, and required move to break even.
- Block live trading below the dynamically computed minimum viable account size.

## US Review Items

- Determine whether the platform creates investment adviser, broker-dealer, commodity trading advisor, or money services business obligations.
- Review FinCEN treatment of administrators/exchangers of convertible virtual currency.
- Review CFTC jurisdiction and customer advisories for virtual currency spot, futures, options, and leveraged products.
- Review SEC treatment if any supported crypto asset or strategy may involve securities.
- Review state money transmission laws if custody, exchange, or money movement is introduced.

## Data Privacy

- GDPR: right to access, export, correction, deletion, and explicit processing consent.
- CCPA/CPRA: notice, access, deletion, correction, opt-out where applicable.
- Do not sell or share user trading data with third parties.
- Keep data retention schedule documented and enforceable.

## Exchange Terms of Service

Before enabling an exchange:

- Verify automated trading is permitted.
- Verify API key permission requirements.
- Verify rate limits and market-data redistribution rules.
- Verify user data storage requirements.
- Verify WebSocket and scraping restrictions.

Telegram note:

- Prefer official Bot API and user-consented channels.
- Do not scrape private user communications.
- Review Telegram ToS before ingesting messages.

## Audit Retention

- Keep audit logs for at least 7 years unless jurisdiction requires more.
- Audit log must include actor, action, resource, timestamp, IP address, result, and trace ID.
- Historical audit records must not be edited in place.

## Tax Reporting

- Track FIFO cost basis by default.
- Store acquisition and disposal dates.
- Export CSV and PDF reports.
- Preserve fees and funding costs separately.
- Let users select FIFO, LIFO, or HIFO only where legally allowed.

## Pre-Launch Legal Gate

- Legal review complete.
- Exchange ToS review complete.
- Privacy policy complete.
- Terms of service complete.
- Risk disclosures reviewed.
- Support and complaint process defined.
- Incident response and breach notification obligations documented.
