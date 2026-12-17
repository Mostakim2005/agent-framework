# Security Supplement (OWASP 2025/2026, Threat Modeling, Supply Chain & Sharp Edges)

Distilled from OpenCode intake skills (`owasp-security`, `security-review`, `security-threat-model`, `supply-chain-risk-auditor`, `sharp-edges`) as a companion to `AUDITS.md` Module 2 (Security).

## 1. OWASP Top 10:2025 & LLM/Agentic 2026 Checks
- Verify OWASP Top 10:2025 categories (broken access control, crypto failures, injection, insecure design, misconfiguration, vulnerable components, auth failures, integrity failures, logging/monitoring, SSRF).
- For AI/LLM or agentic surfaces, check prompt injection, insecure output handling, excessive agency/tool permissions, unbounded consumption, and sensitive data disclosure.
- Validate exploitability before reporting: confirm the untrusted data boundary, concrete abuse path, and real impact.

## 2. Threat Modeling Workflow
1. Scope and extract the system model (components, data stores, external actors).
2. Derive trust boundaries, assets, and entry points.
3. Calibrate attacker capabilities against each asset.
4. Enumerate threats as concrete abuse paths and prioritize by likelihood x impact.

## 3. Supply-Chain Risk Audit
- Inspect lockfiles, transitive dependencies, unpinned floating versions, install/postinstall scripts, typosquatting risk, and abandoned/unmaintained packages.
- Prefer stdlib or minimal vetted dependencies over deep dependency trees.

## 4. Sharp Edges Analysis
- Audit APIs and configs for **algorithm/mode selection footguns** (e.g., JWT `alg: none`, ECB mode, weak hashes) and **dangerous defaults** (open CORS, permissive file permissions, disabled TLS verification, fail-open auth).
- Reject rationalizations ("internal only", "callers will pass safe values")—make the safe path the default.
