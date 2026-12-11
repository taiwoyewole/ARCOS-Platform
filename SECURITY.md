# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x (main) | Yes |

## Reporting a vulnerability

ARCOS executes remediation actions against infrastructure. A flaw in the Governance guard,
the action selector, or an executor adapter could cause real damage in a deployment.
Please report such issues privately.

- Open a private report at **https://github.com/taiwoyewole/ARCOS-Platform/security/advisories/new**, or
- Contact the maintainer listed in `.github/CODEOWNERS` through GitHub.

Please include a reproduction and the module involved. You will get an acknowledgement
within 72 hours and a fix or mitigation plan within 14 days for confirmed issues. We will
credit reporters in the release notes unless they prefer otherwise.

## Scope notes

- The reference `EventBus` is in-process and unauthenticated by design. Deployments must
  use a transport with authentication and encryption.
- The default `Executor` is a no-op. Real executors must enforce least privilege.
- Audit logs written with `arcos demo --audit-log`, or exported from `EventBus.history()`,
  contain component, region, and workload names. Treat them as internal data and redact
  them before attaching them to a public issue.
