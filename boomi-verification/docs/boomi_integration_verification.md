# Boomi Integration — Verification Test Cases

**Scope:** Verification of a Boomi Integration deployment after installation/upgrade of the runtime (Atom / Molecule / Atom Cloud) and after deploying integration processes. Covers runtime health, connectivity, process deployment & execution, connectors, error handling, scheduling/listeners, security, and operations.

---

## 1. Document Control

| Field | Value |
|---|---|
| Document title | Boomi Integration Verification Test Plan |
| Version | 1.0 |
| Environment | DEV / TEST / STAGE / PROD (circle one) |
| Runtime type | Atom / Molecule / Atom Cloud |
| Prepared by | _________________ |
| Reviewed by | _________________ |
| Date | _________________ |

---

## 2. Pre-requisites & Assumptions

- Boomi runtime (Atom/Molecule/Atom Cloud) is installed and attached to the correct account/environment.
- Runtime shows **Online** in Atom Management (Manage → Atom Management).
- At least one integration **process** (e.g., a simple source→map→target flow) is built and ready to deploy.
- Connector credentials/connections are configured (DB, SFTP/FTP, HTTP/SOAP/REST, mail, disk, ERP/SaaS apps as applicable).
- Test data sets and a sandbox/test target system are available.
- Tester has access to: Boomi Platform UI, runtime host OS, and any source/target systems.

---

## 3. Environment Reference (fill in)

| Item | Value |
|---|---|
| Runtime name / ID | |
| Runtime type | Atom / Molecule / Cloud |
| Environment (classification) | Test / Prod |
| Host(s) / nodes | |
| Install path | |
| Java/JRE version | |
| Proxy (if any) | |
| Key connections under test | |

---

## 4. Conventions

- **Priority:** P1 (Critical/blocker), P2 (High), P3 (Medium).
- **Result:** Pass / Fail / Blocked / N/A.
- Each case lists Pre-conditions, Steps, Test data, Expected result, Actual result (filled by tester).

---

## 5. Runtime / Installation Verification

### TC-RT-01 — Runtime is Online (P1)
- **Steps:** Manage → Atom Management → select runtime; check status. On host, verify the Atom service is running (`systemctl status atom` / service status; check `atom.log`).
- **Expected:** Status = Online; service running; no startup errors in logs.

### TC-RT-02 — Runtime attached to correct account & environment (P1)
- **Steps:** Confirm runtime appears under the intended account and is attached to the correct environment (Test/Prod classification).
- **Expected:** Correct account; correct environment attachment; classification matches intended (no Prod process running on a Test runtime or vice versa).

### TC-RT-03 — Runtime version / build matches target (P3)
- **Steps:** Atom Management → Properties; verify runtime build/version and JRE version.
- **Expected:** Version, build, and Java version match the deployment standard.

### TC-RT-04 — Molecule cluster nodes all online (P1, Molecule only)
- **Steps:** For Molecule, verify all cluster nodes show as head/forked and online; check shared directory accessibility from all nodes.
- **Expected:** All nodes online; cluster healthy; shared/working dirs reachable by all nodes.

### TC-RT-05 — Outbound connectivity & proxy (P1)
- **Steps:** From host, verify outbound HTTPS to Boomi platform and to required endpoints (curl/nc); confirm proxy settings if used.
- **Expected:** Runtime communicates with platform; required outbound endpoints reachable; no blocked-connection errors.

### TC-RT-06 — Disk, memory & JVM heap sizing (P2)
- **Steps:** Check container/JVM heap settings, available disk on working/temp dirs, and memory headroom.
- **Expected:** Heap sized per sizing guide; sufficient free disk; no OutOfMemory in logs.

### TC-RT-07 — Time sync (NTP) (P3)
- **Steps:** Check host time/NTP.
- **Expected:** Host time in sync; scheduled processes will fire at correct times.

---

## 6. Deployment Verification

### TC-DEP-01 — Process deploys successfully to environment (P1)
- **Steps:** Deploy the test process to the target environment; check Deploy → Deployment history.
- **Expected:** Deployment succeeds; correct version listed against the runtime/environment.

### TC-DEP-02 — Correct packaged component version deployed (P2)
- **Steps:** Verify the deployed packaged-component version matches the intended release.
- **Expected:** Version/notes match; no stale version active.

### TC-DEP-03 — Environment extensions applied (P1)
- **Steps:** Manage → Environment Extensions; verify connection settings, dynamic process properties, cross-reference tables, and trading-partner values for the target environment.
- **Expected:** Environment-specific values (URLs, credentials, paths) are correctly overridden — not pointing at another environment.

### TC-DEP-04 — Rollback / redeploy of previous version (P2)
- **Steps:** Redeploy a prior version, confirm it activates, then restore the intended version.
- **Expected:** Rollback works cleanly; intended version active at end.

---

## 7. Connection / Connector Verification

### TC-CON-01 — Database connection test (P1)
- **Steps:** Open the DB connection; use Test Connection (or run a process that queries the DB).
- **Expected:** Connection succeeds; query returns expected rows; credentials valid.

### TC-CON-02 — SFTP/FTP connection & file operations (P1)
- **Steps:** Test connection; list/get/put a file via a process.
- **Expected:** Auth succeeds; file read/write to correct remote path works; permissions correct.

### TC-CON-03 — HTTP/REST connection (P1)
- **Steps:** Invoke a REST endpoint via the HTTP Client connector with valid auth.
- **Expected:** 2xx response; payload mapped correctly; TLS validated.

### TC-CON-04 — SOAP / Web Service connection (P2)
- **Steps:** Call the SOAP service; validate request/response against WSDL.
- **Expected:** Valid SOAP response; no schema/WSDL errors.

### TC-CON-05 — Mail / SMTP connection (P3)
- **Steps:** Trigger a process step that sends an email/notification.
- **Expected:** Email delivered to recipient; correct subject/body.

### TC-CON-06 — SaaS/ERP application connector (e.g., Salesforce/NetSuite/SAP) (P1)
- **Steps:** Test connection; run a query/create operation against the app in sandbox.
- **Expected:** Auth (OAuth/token) succeeds; CRUD/query works; correct objects/fields.

### TC-CON-07 — Invalid credentials handled gracefully (P2)
- **Steps:** Temporarily use bad credentials in a non-prod connection; run the process.
- **Expected:** Clear authentication error; process fails cleanly with meaningful message (no hang).

---

## 8. Process Execution Verification

### TC-EXE-01 — Manual execution (happy path) (P1)
- **Steps:** Execute the test process manually with valid input data.
- **Expected:** Status = Complete; expected number of documents; output delivered to target correctly.

### TC-EXE-02 — Data transformation / mapping accuracy (P1)
- **Steps:** Compare output records against expected mapping (field-by-field for a sample).
- **Expected:** All mapped fields correct; data types/formats/defaults applied; no truncation.

### TC-EXE-03 — Document/record counts reconcile (P1)
- **Steps:** Compare source count vs target count (and any filtered/rejected counts).
- **Expected:** Counts reconcile (in = out + filtered/rejected); no silent data loss.

### TC-EXE-04 — Large-volume / performance run (P2)
- **Steps:** Run with a production-like volume; record duration and resource use.
- **Expected:** Completes within SLA; no timeout/OOM; throughput acceptable.

### TC-EXE-05 — Idempotency / no duplicate processing (P2)
- **Steps:** Re-run with the same input (where applicable); check target for duplicates.
- **Expected:** No unintended duplicates (dedup/cross-reference logic works as designed).

### TC-EXE-06 — Special characters / encoding (P3)
- **Steps:** Process records with Unicode/special characters and edge values.
- **Expected:** Characters preserved end-to-end; correct encoding (UTF-8) maintained.

---

## 9. Scheduling, Listeners & Triggers

### TC-SCH-01 — Scheduled process fires on schedule (P1)
- **Steps:** Confirm the deployed process has the correct schedule; wait for/observe a scheduled run.
- **Expected:** Process triggers at the scheduled time; runs to completion.

### TC-SCH-02 — Listener / real-time process is active (P1, if applicable)
- **Steps:** For listener processes (web service server, JMS, queue), confirm listener status = Listening; send a test message/request.
- **Expected:** Listener active; inbound request/message processed in real time.

### TC-SCH-03 — Web Service Server (shared) responds (P2, if applicable)
- **Steps:** Call the deployed Web Service Server endpoint hosted on the runtime.
- **Expected:** Correct response; auth enforced; routes to correct process.

### TC-SCH-04 — Queue / message connector (Boomi AtomSphere queues / JMS) (P2, if applicable)
- **Steps:** Publish to and consume from the queue via processes.
- **Expected:** Messages delivered once; ordering/retry behavior as configured.

---

## 10. Error Handling & Resilience

### TC-ERR-01 — Invalid input data handled (P1)
- **Steps:** Feed malformed/invalid records; run the process.
- **Expected:** Errors caught (try/catch path); good records still processed or run fails cleanly per design; clear error documents.

### TC-ERR-02 — Target system unavailable (P2)
- **Steps:** Make the target temporarily unreachable; run the process.
- **Expected:** Process fails gracefully with meaningful error; retry/notification logic behaves as designed.

### TC-ERR-03 — Process reporting & error notifications (P2)
- **Steps:** Trigger a failure; check Manage → Process Reporting and configured alerts/email.
- **Expected:** Failure visible in Process Reporting with error detail; notification/alert sent to the right recipients.

### TC-ERR-04 — Retry / resubmit of failed documents (P2)
- **Steps:** Resubmit/rerun failed documents from Process Reporting.
- **Expected:** Resubmission works; previously failed docs process successfully after fix.

### TC-ERR-05 — Runtime restart recovery (P2)
- **Steps:** Restart the runtime; verify scheduled/listener processes resume; in-flight handling per design.
- **Expected:** Runtime returns Online; schedules/listeners resume automatically; no stuck executions.

---

## 11. Security & Data Protection

### TC-SECU-01 — Credentials stored securely (P1)
- **Steps:** Confirm connection credentials use secure/encrypted storage and environment extensions, not hard-coded in process.
- **Expected:** No plaintext secrets in process/components; credentials encrypted.

### TC-SECU-02 — TLS for all external connections (P2)
- **Steps:** Verify HTTPS/SFTP (not plaintext HTTP/FTP) for external endpoints; check cert trust.
- **Expected:** Encrypted transport enforced; valid certs.

### TC-SECU-03 — No sensitive data in logs (P2)
- **Steps:** Run processes; inspect process logs and document tracking.
- **Expected:** PII/secrets are masked/not logged; document-tracking fields don't expose sensitive data.

### TC-SECU-04 — Least-privilege account access (P3)
- **Steps:** Review service accounts used by connections and runtime OS user.
- **Expected:** Accounts scoped to least privilege required.

---

## 12. Operations & Monitoring

### TC-OPS-01 — Process Reporting shows executions (P2)
- **Steps:** Run several processes; check Manage → Process Reporting filters and detail.
- **Expected:** Executions logged with status, counts, duration, and document detail.

### TC-OPS-02 — Atom/runtime logs accessible (P3)
- **Steps:** Download/view container and process logs from Atom Management.
- **Expected:** Logs retrievable; log level appropriate; rotation configured.

### TC-OPS-03 — Alerts / notifications configured (P2)
- **Steps:** Verify account/runtime alert subscriptions (outage, errors) are set.
- **Expected:** Right people notified on runtime offline / process failure.

### TC-OPS-04 — Purge / data retention settings (P3)
- **Steps:** Confirm purge schedule for processed data/logs/temp.
- **Expected:** Retention/purge configured per policy; disk doesn't grow unbounded.

---

## 13. Results Summary

| Test ID | Description | Priority | Result | Defect/Notes |
|---|---|---|---|---|
| TC-RT-01 | Runtime Online | P1 | | |
| TC-RT-02 | Correct account/environment | P1 | | |
| TC-RT-03 | Version/build | P3 | | |
| TC-RT-04 | Molecule nodes online | P1 | | |
| TC-RT-05 | Outbound connectivity/proxy | P1 | | |
| TC-RT-06 | Disk/memory/heap | P2 | | |
| TC-RT-07 | Time sync | P3 | | |
| TC-DEP-01 | Process deploys | P1 | | |
| TC-DEP-02 | Correct version deployed | P2 | | |
| TC-DEP-03 | Environment extensions | P1 | | |
| TC-DEP-04 | Rollback/redeploy | P2 | | |
| TC-CON-01 | DB connection | P1 | | |
| TC-CON-02 | SFTP/FTP | P1 | | |
| TC-CON-03 | HTTP/REST | P1 | | |
| TC-CON-04 | SOAP/WS | P2 | | |
| TC-CON-05 | Mail/SMTP | P3 | | |
| TC-CON-06 | SaaS/ERP connector | P1 | | |
| TC-CON-07 | Invalid creds handled | P2 | | |
| TC-EXE-01 | Manual happy path | P1 | | |
| TC-EXE-02 | Mapping accuracy | P1 | | |
| TC-EXE-03 | Counts reconcile | P1 | | |
| TC-EXE-04 | Volume/performance | P2 | | |
| TC-EXE-05 | Idempotency | P2 | | |
| TC-EXE-06 | Special chars/encoding | P3 | | |
| TC-SCH-01 | Scheduled run | P1 | | |
| TC-SCH-02 | Listener active | P1 | | |
| TC-SCH-03 | Web Service Server | P2 | | |
| TC-SCH-04 | Queue/JMS | P2 | | |
| TC-ERR-01 | Invalid input handled | P1 | | |
| TC-ERR-02 | Target unavailable | P2 | | |
| TC-ERR-03 | Reporting/notifications | P2 | | |
| TC-ERR-04 | Retry/resubmit | P2 | | |
| TC-ERR-05 | Restart recovery | P2 | | |
| TC-SECU-01 | Secure credentials | P1 | | |
| TC-SECU-02 | TLS external | P2 | | |
| TC-SECU-03 | No sensitive data in logs | P2 | | |
| TC-SECU-04 | Least privilege | P3 | | |
| TC-OPS-01 | Process Reporting | P2 | | |
| TC-OPS-02 | Logs accessible | P3 | | |
| TC-OPS-03 | Alerts configured | P2 | | |
| TC-OPS-04 | Purge/retention | P3 | | |

---

## 14. Sign-off

| Role | Name | Decision (Approve / Reject) | Date |
|---|---|---|---|
| QA Lead | | | |
| Integration Developer/Owner | | | |
| Operations | | | |

**Exit criteria:** All P1 cases Pass; no open P1/P2 defects in data accuracy or security; results table completed and signed off.
