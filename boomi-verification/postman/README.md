# Boomi Verification — Postman / Newman

HTTP-level automated checks for **Boomi Integration** (AtomSphere Platform API) and the
**API Gateway**. Use the Postman GUI for exploration or Newman for CI.

> Note: Postman/Newman runs HTTP only. Raw TCP port scans and per-protocol TLS handshake
> checks (TC-COM-02 / TC-COM-05 / TC-EXT-05) live in the **pytest** suite instead.

## Files
- `Boomi_Verification.postman_collection.json` — the collection (requests + test scripts).
- `Boomi_Verification.postman_environment.json` — environment **template** (fill in IDs/URLs).
- `run_newman.sh` — convenience runner that injects secrets from env vars.

## Postman GUI
1. Import both JSON files.
2. Select the *Boomi Verification* environment, fill in `boomi_account`, `runtime_id`,
   `environment_id`, `test_process_id`, and gateway `*_base` URLs. Put secrets
   (`boomi_user`, `boomi_password`, `*_api_key`) in the environment as **secret** vars.
3. Run the collection (Runner). Each request's `Tests` tab asserts the matrix expectations.
   Requests whose required variables are empty **skip themselves** via a pre-request script.

## Newman (CLI / CI)
```bash
npm install -g newman newman-reporter-htmlextra

export BOOMI_USER="BOOMI_TOKEN.you@example.com"
export BOOMI_PASSWORD="<token>"
export BOOMI_ACCOUNT="<account-id>"
export GATEWAY_INTERNAL_API_KEY="Bearer ..."   # optional
export GATEWAY_EXTERNAL_API_KEY="Bearer ..."   # optional

# fill non-secret IDs/URLs in the environment json first, then:
./run_newman.sh
# -> writes newman-report.html ; non-zero exit on any failed assertion
```

## Test ID mapping
Each request is named with its matrix ID (e.g. `TC-RT-01`, `TC-COM-07`, `TC-EXT-12`) so
results trace directly back to the test matrix spreadsheet.
