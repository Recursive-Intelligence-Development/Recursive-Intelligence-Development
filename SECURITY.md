# Security policy

RID is an AI development framework. Do not use it as a safety-critical or autonomous system where failure could cause harm without independent validation and appropriate safeguards.

## Reporting a vulnerability

Please do not disclose suspected vulnerabilities in public issues or pull requests.

Use GitHub's **Report a vulnerability** / private vulnerability reporting option on this repository's Security tab when it is available. If private reporting is unavailable, contact the repository maintainer through their GitHub profile and request a private reporting channel before sending technical details.

Include:
- affected version, commit, or package;
- impact and realistic attack conditions;
- minimal reproduction steps or a proof of concept;
- any suggested mitigation.

Do not include real credentials, private user data, or third-party dataset material in a report.

There is currently no paid bug-bounty programme, guaranteed reward, or response-time SLA. Do not assume that a report is eligible for compensation.

## Supported release status

The latest published stable Python distribution is ridpy==3.2.0. The V3 implementation is exposed through the public `rid.*` namespace; the separately named `ridpy-v2` distribution preserves the V2 compatibility provider. Assess reports against the exact package and version affected. Reports affecting a published release or the current development branch will be triaged, but no response-time or remediation-time SLA is promised.

Security scans and passing CI are not substitutes for independent security review or a penetration test.
