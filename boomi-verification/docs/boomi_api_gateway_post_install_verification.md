# Boomi API Gateway — Post-Installation Verification Test Cases

**Scope:** Verification of Boomi API Gateway deployment for **Internal** and **External** gateway configurations after installation/upgrade.
**Components covered:** API Gateway runtime, Authentication Broker, Atom/Molecule (or Cloud) runtime, load balancer/reverse proxy, DNS, TLS/SSL, API Management portal publishing.

---

## 1. Document Control

| Field | Value |
|---|---|
| Document title | Boomi API Gateway Post-Installation Verification Test Plan |
| Version | 1.0 |
| Environment | DEV / TEST / STAGE / PROD (circle one) |
| Gateway type | Internal / External / Both |
| Prepared by | _________________ |
| Reviewed by | _________________ |
| Date | _________________ |

---

## 2. Pre-requisites & Assumptions

- API Gateway and Authentication Broker have been installed and show **Running** status in the Boomi Platform (Manage → Gateways / Atom Management).
- A valid TLS certificate (CA-signed for external; internal CA or CA-signed for internal) is installed on the gateway listener.
- At least one **test API** (e.g., a simple "Hello"/echo REST service) is deployed and published to the gateway.
- Test API keys / OAuth client credentials / Basic Auth users are provisioned for authenticated test cases.
- Network: firewall rules, DNS records, and load balancer pools are configured for both internal and external endpoints.
- Tester has access to: Boomi Platform UI, gateway host OS, and a client capable of HTTP calls (curl / Postman).

---

## 3. Environment & Endpoint Reference (fill in)

| Item | Internal | External |
|---|---|---|
| Gateway hostname / FQDN | `api-int.example.com` | `api.example.com` |
| Gateway IP / VIP | | |
| HTTP port | | |
| HTTPS port | 443 | 443 |
| Auth Broker port | | |
| Base API path | `/ws/rest/...` or custom | |
| Load balancer / proxy | | |
| TLS cert CN / SAN | | |

---

## 4. Test Case Conventions

- **Priority:** P1 (Critical / blocker), P2 (High), P3 (Medium).
- **Result:** Pass / Fail / Blocked / N/A.
- Each test lists **Pre-conditions**, **Steps**, **Test data**, **Expected result**, and **Actual result** (to be filled by tester).

---

## 5. Common (Both Internal & External) Test Cases

### TC-COM-01 — Gateway service/process is running (P1)
- **Pre-condition:** Installation complete, host reachable.
- **Steps:**
  1. On the gateway host, check the runtime service status (`systemctl status atom` / `boomi` service, or Atom Management → Status in UI).
  2. Confirm the API Gateway component shows **Online/Running** in Boomi Platform (Manage → API Management → Gateways).
- **Expected:** Process is active; UI status = Online; no error in last restart.

### TC-COM-02 — Listener ports are open and bound (P1)
- **Steps:**
  1. On host: `netstat -tlnp | grep <gateway_port>` (or `ss -tlnp`).
  2. From a client: `telnet <fqdn> 443` / `nc -vz <fqdn> 443`.
- **Expected:** Gateway is listening on configured HTTP/HTTPS ports; TCP connection succeeds.

### TC-COM-03 — Health / liveness endpoint responds (P1)
- **Steps:** `curl -k https://<fqdn>/<health-or-base-path>`.
- **Expected:** HTTP 200 (or expected gateway default response, e.g. 404 with gateway header proving the gateway, not the proxy, answered).

### TC-COM-04 — TLS/SSL handshake succeeds with valid certificate (P1)
- **Steps:**
  1. `openssl s_client -connect <fqdn>:443 -servername <fqdn>`.
  2. Inspect certificate chain, CN/SAN, validity dates, issuer.
- **Expected:** Handshake completes; cert CN/SAN matches FQDN; chain complete; not expired; correct issuer (public CA for external, internal/public CA for internal).

### TC-COM-05 — Weak/deprecated TLS protocols are disabled (P2)
- **Steps:** Attempt `openssl s_client -connect <fqdn>:443 -tls1` and `-tls1_1`; run a TLS scan (e.g., `testssl.sh` / `nmap --script ssl-enum-ciphers`).
- **Expected:** TLS 1.0/1.1 rejected; only TLS 1.2/1.3 with strong ciphers accepted.

### TC-COM-06 — Deploy & invoke a test API through the gateway (P1)
- **Steps:**
  1. Publish the test API to the gateway.
  2. Call `GET https://<fqdn>/<api-path>` with valid request.
- **Expected:** HTTP 200 with expected payload; response routed through gateway (verify gateway response headers / correlation ID).

### TC-COM-07 — Authentication enforcement (P1)
- **Steps:**
  1. Call a secured API **without** credentials.
  2. Call the same API **with** valid credentials (API key / OAuth token / Basic).
- **Expected:** Unauthenticated → 401/403; authenticated → 200.

### TC-COM-08 — Invalid credentials are rejected (P2)
- **Steps:** Call secured API with a wrong/expired API key or token.
- **Expected:** 401 Unauthorized; no backend invocation; event logged.

### TC-COM-09 — Rate limiting / throttling policy works (P2)
- **Pre-condition:** A rate-limit policy is attached to the test API.
- **Steps:** Send requests exceeding the configured limit in the window.
- **Expected:** Excess requests return 429 Too Many Requests; counter resets after window.

### TC-COM-10 — Request/response logging & auditing (P2)
- **Steps:** Make several calls; check gateway logs and Boomi API usage dashboard (Manage → API Usage).
- **Expected:** Calls recorded with timestamp, client, status, latency; no sensitive data (keys/PII) logged in clear text.

### TC-COM-11 — Error handling for backend down (P2)
- **Steps:** Stop/disable the backend service; call the API.
- **Expected:** Gateway returns a clean 502/503 with standardized error body, not a stack trace.

### TC-COM-12 — Authentication Broker connectivity (P1)
- **Steps:** Verify the gateway → Auth Broker link (Atom Management); make an authenticated call requiring broker validation.
- **Expected:** Broker reachable; token/key validation succeeds; no broker timeout errors in logs.

### TC-COM-13 — Restart / failover resilience (P2)
- **Steps:** Restart the gateway runtime (or fail over one node in a cluster/molecule); re-run TC-COM-06.
- **Expected:** Gateway returns to Online automatically; API calls succeed after restart; in cluster, no downtime during single-node failover.

### TC-COM-14 — Time sync & certificate clock validity (P3)
- **Steps:** Check host time/NTP; verify cert validity window.
- **Expected:** Host time in sync (NTP); no cert "not yet valid"/"expired" errors.

### TC-COM-15 — Version & build verification (P3)
- **Steps:** Confirm installed gateway/runtime version matches the intended release (Atom Management → Properties / About).
- **Expected:** Version, build, and patch level match the deployment target.

---

## 6. Internal Gateway-Specific Test Cases

### TC-INT-01 — Internal DNS resolution (P1)
- **Steps:** From an internal client: `nslookup api-int.example.com` / `dig api-int.example.com`.
- **Expected:** Resolves to the **internal** VIP/IP only; not resolvable/registered externally.

### TC-INT-02 — Reachable only from internal network segments (P1)
- **Steps:**
  1. From an internal host (corporate LAN/VPN), call the internal endpoint.
  2. From an external/public network, attempt the same internal FQDN/IP.
- **Expected:** Internal call succeeds; external attempt fails (no route / connection refused / firewall block).

### TC-INT-03 — Firewall rules restrict to internal CIDRs (P1)
- **Steps:** Review firewall/security-group rules for the internal listener; attempt access from an out-of-scope subnet.
- **Expected:** Only approved internal CIDRs permitted; all others denied.

### TC-INT-04 — Internal CA / certificate trust (P2)
- **Steps:** From an internal managed client (with corporate root CA), call over HTTPS without `-k`.
- **Expected:** TLS validates cleanly using the internal/corporate trust store; no cert warnings on managed endpoints.

### TC-INT-05 — Backend/system connectivity from internal gateway (P1)
- **Steps:** Invoke an API that calls an internal backend (DB, ERP, internal microservice).
- **Expected:** Gateway reaches internal backend; full round-trip succeeds; latency within expected range.

### TC-INT-06 — Internal load balancer / VIP routing (P2)
- **Steps:** Send repeated calls through the internal VIP; check distribution across nodes; check LB health-check status.
- **Expected:** Traffic balanced across healthy nodes; LB marks down nodes correctly.

### TC-INT-07 — Internal auth integration (LDAP/AD/SSO) (P2)
- **Pre-condition:** Internal APIs use corporate directory auth.
- **Steps:** Authenticate with valid and invalid directory credentials.
- **Expected:** Valid corporate user authorized; invalid rejected; group/role mapping enforced.

### TC-INT-08 — Not exposed via public ingress (P1 — security)
- **Steps:** Confirm internal gateway is not listed in public DNS, public LB pools, or WAF/ingress for the external domain.
- **Expected:** No public exposure of the internal endpoint.

---

## 7. External Gateway-Specific Test Cases

### TC-EXT-01 — Public DNS resolution (P1)
- **Steps:** From outside the corporate network: `nslookup api.example.com` / `dig api.example.com`.
- **Expected:** Resolves to the **public/DMZ** VIP/IP correctly from the internet.

### TC-EXT-02 — Reachable from the public internet (P1)
- **Steps:** From an external client (no VPN), call `https://api.example.com/<api-path>`.
- **Expected:** Endpoint reachable; valid call returns 200.

### TC-EXT-03 — Public CA-signed certificate & full chain (P1)
- **Steps:** `openssl s_client -connect api.example.com:443 -servername api.example.com`; verify chain in a browser.
- **Expected:** Publicly trusted CA; complete chain (no missing intermediates); no browser warning; CN/SAN matches public FQDN.

### TC-EXT-04 — WAF / DMZ protection in path (P1 — security)
- **Steps:** Confirm traffic traverses WAF/reverse proxy in DMZ; send a malicious-pattern request (e.g., SQLi/XSS test string in a non-prod test).
- **Expected:** WAF inspects/blocks known attack patterns; gateway sits behind DMZ, not directly internet-exposed at the host level.

### TC-EXT-05 — Only intended ports exposed externally (P1)
- **Steps:** External port scan of the public IP (e.g., `nmap api.example.com`).
- **Expected:** Only 443 (and 80→redirect if applicable) open; management/admin/auth-broker ports NOT externally reachable.

### TC-EXT-06 — HTTP → HTTPS redirect / HTTP disabled (P2)
- **Steps:** `curl -I http://api.example.com/<path>`.
- **Expected:** 301/308 redirect to HTTPS, or HTTP refused — no plaintext API access.

### TC-EXT-07 — Security response headers present (P2)
- **Steps:** Inspect response headers (`curl -I https://...`).
- **Expected:** HSTS present; server/version banners suppressed; no internal hostnames/IPs leaked in headers or errors.

### TC-EXT-08 — External API key / OAuth flow for partners (P1)
- **Steps:** Using a partner/external client app, complete API key or OAuth 2.0 client-credentials flow and call a published API.
- **Expected:** Token issued by Auth Broker; authenticated call succeeds; scopes enforced.

### TC-EXT-09 — Developer Portal / API publishing visible externally (P2)
- **Pre-condition:** APIs published to external developer portal.
- **Steps:** From the internet, browse the developer/API portal; confirm only intended APIs are listed.
- **Expected:** Public APIs visible; internal-only APIs NOT listed; documentation/try-it works through external endpoint.

### TC-EXT-10 — Rate limiting & abuse protection at the edge (P2)
- **Steps:** Run a burst/load test from external client against an external API.
- **Expected:** 429 throttling enforced; gateway/WAF protects against simple flood; backend not overwhelmed.

### TC-EXT-11 — CORS policy for browser clients (P3)
- **Pre-condition:** External APIs consumed by browser apps.
- **Steps:** Send a cross-origin preflight (`OPTIONS`) request.
- **Expected:** Correct CORS headers returned only for allowed origins.

### TC-EXT-12 — No management/admin endpoints exposed externally (P1 — security)
- **Steps:** Attempt to reach Boomi platform/admin/atom-management/auth-broker admin paths from the internet.
- **Expected:** All admin/management interfaces blocked externally (connection refused / 403 / not routed).

---

## 8. Negative & Security Cross-Checks (Both)

| ID | Check | Expected |
|---|---|---|
| TC-SEC-01 | Access secured API with no token | 401/403 |
| TC-SEC-02 | Replay an expired token | Rejected |
| TC-SEC-03 | Oversized payload / malformed JSON | Clean 400, no crash |
| TC-SEC-04 | Method not allowed (e.g., DELETE on GET-only) | 405 |
| TC-SEC-05 | Unknown route / path | 404 from gateway |
| TC-SEC-06 | Error responses leak no stack trace / internal IPs | Sanitized error body |
| TC-SEC-07 | TLS scan shows no weak ciphers | Pass scan |

---

## 9. Results Summary

| Test ID | Description | Priority | Internal Result | External Result | Defect/Notes |
|---|---|---|---|---|---|
| TC-COM-01 | Gateway running | P1 | | | |
| TC-COM-02 | Ports open | P1 | | | |
| TC-COM-03 | Health endpoint | P1 | | | |
| TC-COM-04 | TLS handshake | P1 | | | |
| TC-COM-05 | Weak TLS disabled | P2 | | | |
| TC-COM-06 | Invoke test API | P1 | | | |
| TC-COM-07 | Auth enforcement | P1 | | | |
| TC-COM-08 | Invalid creds rejected | P2 | | | |
| TC-COM-09 | Rate limiting | P2 | | | |
| TC-COM-10 | Logging/audit | P2 | | | |
| TC-COM-11 | Backend-down handling | P2 | | | |
| TC-COM-12 | Auth Broker connectivity | P1 | | | |
| TC-COM-13 | Restart/failover | P2 | | | |
| TC-COM-14 | Time/cert validity | P3 | | | |
| TC-COM-15 | Version verification | P3 | | | |
| TC-INT-01 | Internal DNS | P1 | | N/A | |
| TC-INT-02 | Internal-only reachability | P1 | | N/A | |
| TC-INT-03 | Firewall to internal CIDRs | P1 | | N/A | |
| TC-INT-04 | Internal CA trust | P2 | | N/A | |
| TC-INT-05 | Internal backend connectivity | P1 | | N/A | |
| TC-INT-06 | Internal LB/VIP | P2 | | N/A | |
| TC-INT-07 | LDAP/AD/SSO auth | P2 | | N/A | |
| TC-INT-08 | Not publicly exposed | P1 | | N/A | |
| TC-EXT-01 | Public DNS | P1 | N/A | | |
| TC-EXT-02 | Internet reachability | P1 | N/A | | |
| TC-EXT-03 | Public CA cert/chain | P1 | N/A | | |
| TC-EXT-04 | WAF/DMZ protection | P1 | N/A | | |
| TC-EXT-05 | Only 443 exposed | P1 | N/A | | |
| TC-EXT-06 | HTTP→HTTPS redirect | P2 | N/A | | |
| TC-EXT-07 | Security headers | P2 | N/A | | |
| TC-EXT-08 | External key/OAuth flow | P1 | N/A | | |
| TC-EXT-09 | Dev portal publishing | P2 | N/A | | |
| TC-EXT-10 | Edge rate limiting | P2 | N/A | | |
| TC-EXT-11 | CORS policy | P3 | N/A | | |
| TC-EXT-12 | No admin endpoints exposed | P1 | N/A | | |

---

## 10. Sign-off

| Role | Name | Decision (Approve / Reject) | Date |
|---|---|---|---|
| QA Lead | | | |
| Integration/Platform Owner | | | |
| Security Reviewer | | | |

**Exit criteria:** All P1 cases Pass; no open P1/P2 security defects; results table completed and signed off.
