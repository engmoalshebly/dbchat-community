# Security policy

The current preview runs on loopback only, executes a fixed read-only query catalog and is intended for synthetic or non-sensitive local data. It is not a production or multi-tenant database service.

Before public release, the owner must establish a private reporting channel. Once available, use GitHub's private vulnerability reporting feature (Security → Report a vulnerability) rather than publishing sensitive details. Do not test against customers, other users or deployed services without authorization.

Please report the affected version, a high-level description and the environment. Avoid attaching database contents, tokens, credentials or sensitive records. Maintainers should acknowledge reports and coordinate remediation before public disclosure.

Do not expose the preview on public interfaces. No external-host model endpoint is configured. The optional local model handles intent classification only.
