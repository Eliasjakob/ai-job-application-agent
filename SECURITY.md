# Security Policy

## Supported versions

This project is published as educational reference material. Only the latest
commit on `main` receives security fixes.

## Reporting a vulnerability

If you discover a security issue (especially one involving credential
handling, the Google Sheets integration, or anything that could expose user
data), please **do not** open a public GitHub issue.

Instead, contact the maintainer directly:

📧 **[your-security-email@example.com]**

Please include:
1. A clear description of the vulnerability
2. Steps to reproduce or proof of concept
3. The version (commit SHA) you found it on
4. Your assessment of impact (low / medium / high)

You can expect an initial response within **7 days**. We do not have a bug
bounty program but will publicly credit responsible disclosures.

## Out of scope

The following are **not** considered vulnerabilities for this project, since
they are inherent to the educational use case:

- The fact that automating LinkedIn violates their Terms of Service
- Account-suspension risk for users running the agent
- Detection by LinkedIn's anti-bot systems
- Behavioral fingerprinting that identifies Playwright-driven browsers

These are documented in [`docs/05-compliance-disclaimer.md`](docs/05-compliance-disclaimer.md).
