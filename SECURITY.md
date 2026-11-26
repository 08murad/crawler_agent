# Security Policy

MegaMind AI Limited takes the security of the Website Crawler & Document Extraction Pipeline seriously. We appreciate the efforts of security researchers and users who responsibly disclose vulnerabilities and help us maintain a secure and reliable project.

## Supported Versions

Security updates are provided for actively maintained versions of the project.

| Version | Supported |
| ------- | --------- |
| 1.x.x   | :white_check_mark: |
| 0.x.x   | :x: |

Only the latest maintained release within the supported major version receives security updates. Users are encouraged to upgrade to the latest supported release.

*Note: Update this table as the project releases new versions.*

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly.

**Please do not disclose security vulnerabilities through public GitHub issues, discussions, or pull requests.**

### How to Report

Send a detailed vulnerability report to the project maintainers:

**Email:** office@megamind-ai.earth

Use the subject:

`[SECURITY] Vulnerability Report – Website Crawler & Document Extraction Pipeline`

Include the following information whenever possible:

- A clear description of the vulnerability.
- The affected project version or component.
- Steps to reproduce the issue.
- Potential security impact.
- Proof-of-concept code, screenshots, or logs, if available.
- Any suggested mitigation or remediation.

Please avoid including real credentials, personal information, or confidential production data in your report.

### Response Timeline

We aim to follow the response schedule below:

| Stage | Target timeframe |
|---|---|
| Initial acknowledgment | Within 3 business days |
| Initial assessment | Within 7 business days |
| Status update | At least every 7 business days |
| Remediation planning | Based on severity and complexity |
| Security fix and disclosure | Coordinated with the reporter |

These are target response times, not guaranteed deadlines.

### What to Expect

After receiving a report, the maintainers will:

1. Acknowledge receipt of the report.
2. Review and attempt to reproduce the vulnerability.
3. Assess its severity, scope, and potential impact.
4. Determine whether the issue is accepted as a security vulnerability.
5. Develop and test an appropriate fix where necessary.
6. Coordinate disclosure with the reporter.

If a report is accepted, the maintainers will work toward a security fix and may publish a security advisory or updated release.

If a report is declined, the reporter will receive an explanation where possible, including the reason the issue does not qualify as an actionable security vulnerability.

### Responsible Disclosure

We request that security researchers:

- Allow reasonable time for investigation and remediation.
- Avoid publicly disclosing vulnerabilities before coordinated disclosure.
- Do not access, modify, or delete data belonging to other users.
- Do not disrupt services or perform destructive testing.
- Conduct testing only on systems they own or have explicit authorization to assess.

We appreciate responsible security research and will make reasonable efforts to acknowledge valid contributions.

## Security Scope

Security reports may include vulnerabilities affecting:

- Website crawling and URL processing.
- PDF downloading and document processing.
- HTML and document extraction.
- File handling and export functionality.
- SQLite database storage.
- Browser automation and Playwright integration.
- Configuration and environment-variable handling.
- Dependency vulnerabilities.
- Potential server-side request forgery (SSRF), path traversal, arbitrary file access, or code execution.

## Out of Scope

The following are generally not considered security vulnerabilities unless a demonstrable security impact exists:

- Issues in unsupported or outdated versions.
- Vulnerabilities in third-party services outside the project's control.
- Reports without a reproducible security impact.
- General feature requests or functional bugs.
- Social engineering attacks against project contributors.

## Acknowledgments

We appreciate the security researchers and community members who help improve the security of this project through responsible vulnerability disclosure.

**Project:** Website Crawler & Document Extraction Pipeline  
**Organization:** MegaMind AI Limited

Copyright © 2026 MegaMind AI Limited.
