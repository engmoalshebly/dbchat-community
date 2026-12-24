# Contributing to DBChat Community

We welcome reproducible bug reports, documentation (Arabic and English), additional fictional data examples, and improvements to the supported intent catalog.

1. Reproduce the issue against the bundled fictional data and describe your expected result.
2. Keep changes scoped to the Community edition; do not copy proprietary Enterprise code or customer data.
3. Add a test for any new behavior. Run `python -m unittest discover -s tests -v`.
4. Explain the behavior change and limitations in the PR. Keep examples localized in ar/en where appropriate.
5. For a security concern, follow SECURITY.md rather than publishing sensitive details.

Never include API keys, real customer records, private repository information or confidential material in issues, pull requests, fixtures or logs. Preserve the read-only, local-first boundary even in testing.
