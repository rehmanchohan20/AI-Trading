# Security Architecture and Threat Model

## Security Baseline

- JWT access tokens expire after 15 minutes.
- Refresh tokens rotate on every use.
- TOTP 2FA is required before enabling live trading or using the admin kill switch.
- API keys are encrypted using AES-256 at rest and never logged.
- Secrets are stored in HashiCorp Vault or AWS Secrets Manager, not in committed files.
- TLS 1.3 is required in transit.
- RBAC roles: admin, trader, read-only, api-only.
- Redis token bucket rate limiting applies per user, IP, and endpoint.
- Every login, API call, configuration change, signal, order, and override is audit logged.

## Threat Model

| Threat | Risk | Mitigation |
| --- | --- | --- |
| Stolen exchange API key | Unauthorized trading or withdrawal | Enforce trade-only keys, encrypt at rest, verify permissions, no withdrawal permission, alert on key use anomalies |
| SQL injection | Data exfiltration or manipulation | Parameterized queries, ORM/query builder, least-privilege DB roles, WAF rules |
| XSS | Session theft or trade manipulation | Strict CSP, output encoding, React escaping, no unsafe HTML, short-lived tokens |
| CSRF | Unauthorized state changes | SameSite cookies, CSRF tokens where cookie auth is used, bearer-only API for programmatic access |
| Insecure deserialization | Remote code execution | Avoid pickle for untrusted data, signed model artifacts, schema validation |
| Model artifact tampering | Bad predictions or hidden logic | Artifact hashes, signed releases, registry access control |
| Data poisoning | Manipulated model features | Cross-exchange reconciliation, anomaly filters, source reputation, quarantine |
| Runaway trading | Excessive fees and losses | Trade frequency circuit breaker, duplicate order hash, hard exposure limits |
| Insider abuse | Unauthorized override or model promotion | RBAC, 2FA, dual approval for live model promotion, immutable audit logs |
| Secrets leakage in logs | Credential compromise | Log redaction tests, structured logging allowlist, secret scanners |
| Supply chain attack | Compromised dependencies | Lockfiles, dependency scanning, pinned images, SBOM generation |

## OWASP Top 10 Controls

- Broken access control: RBAC, ownership checks, admin route isolation.
- Cryptographic failures: TLS 1.3, AES-256 at rest, managed KMS.
- Injection: parameterized SQL and strict schema validation.
- Insecure design: fail-closed phase gates and risk checks.
- Security misconfiguration: hardened container images and explicit security headers.
- Vulnerable components: dependency scanning in CI.
- Authentication failures: short access tokens, refresh rotation, TOTP.
- Software/data integrity failures: signed model artifacts and checksums.
- Logging failures: centralized immutable audit logs.
- SSRF: outbound allowlist and metadata service blocking.

## Pre-Launch Security Checklist

- Independent penetration test completed.
- Exchange API keys verified as trade-only.
- Incident response runbooks tested.
- Secrets scanning enabled in CI.
- Backups restored successfully in a drill.
- Kill switch tested on exchange testnet.
- Audit log tamper-evidence verified.
