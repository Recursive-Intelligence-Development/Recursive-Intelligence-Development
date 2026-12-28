# Security policy

RID is an experimental research framework. Do not use it as a safety-critical or production autonomous system.

## Reporting a vulnerability

Please do not disclose suspected vulnerabilities in public issues or pull requests.

Use GitHub's **Report a vulnerability** / private vulnerability reporting option on this repository's Security tab when it is available. If private reporting is unavailable, contact the repository maintainer through their GitHub profile and request a private reporting channel before sending technical details.

Include:
- affected version, commit, or package;
- impact and realistic attack conditions;
- minimal reproduction steps or a proof of concept;
- any suggested mitigation.

Do not include real credentials, private user data, or third-party dataset material in a report.

## Supported release status

The latest public Python distribution is `rid-v3-core==0.1.1`, an experimental release imported as `rid_v3`. The first stable release candidate is `rid-v3-core==3.0.0`; it is not yet tagged or published. Do not treat experimental artifacts or a passing CI run as evidence of stable compatibility or production readiness. Reports affecting the current development branch or a published release will be triaged; no response-time or remediation-time SLA is promised.

Security scans and passing CI are not substitutes for independent security review or a penetration test.
