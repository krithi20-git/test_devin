# Boomi Automation — pytest suite

Automated verification for **Boomi Integration** and **Boomi API Gateway**, mapping to the
test matrices. Tests are config-driven; anything not configured **skips** (it does not fail),
so you can start small and grow coverage.

## What is automated vs manual

| Area | Automated | Notes |
|---|---|---|
| Runtime online / attachment / type | yes | via AtomSphere Platform API |
| Process deployed / env extensions | yes | API |
| Process execute + completion + doc counts | yes | API (ExecutionRequest + ExecutionRecord) |
| Gateway port / health / TLS / weak-TLS | yes | socket + TLS probes |
| Gateway API invoke / auth enforcement | yes | HTTP |
| External redirect / HSTS / admin-block / ports | yes | HTTP + socket |
| Mapping accuracy, WAF, dev-portal UI | **manual** | marked `@pytest.mark.manual`, skipped |

## Setup

```bash
cd pytest_suite
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml   # then edit
```

## Configure

Edit `config.yaml` (see `config.example.yaml` for all keys). Provide secrets via env vars:

```bash
export BOOMI_USER="BOOMI_TOKEN.you@example.com"   # or plain username
export BOOMI_PASSWORD="<api-token-or-password>"
export BOOMI_ACCOUNT="your-account-id"
# optional gateway API keys for authenticated calls:
export GATEWAY_INTERNAL_API_KEY="Bearer ..."
export GATEWAY_EXTERNAL_API_KEY="Bearer ..."
```

Point the suite at a specific config file with `BOOMI_AUTOMATION_CONFIG=/path/config.yaml`.

## Run

```bash
pytest                       # everything (unconfigured tests skip)
pytest -m integration        # only Integration
pytest -m gateway            # only API Gateway
pytest -m "gateway and not manual"
pytest --html=report.html --self-contained-html   # HTML report (pytest-html)
```

## Mapping to test IDs

Test function names embed the matrix ID, e.g. `test_rt01_runtime_online` -> `TC-RT-01`,
`test_com04_tls_handshake_valid_cert` -> `TC-COM-04`. Manual cases are kept as skipped
placeholders so the matrix stays traceable.

## CI

Exit code is non-zero on any failure. Example GitHub Actions step:

```yaml
- run: pip install -r pytest_suite/requirements.txt
- run: pytest pytest_suite -m "not manual" --html=report.html --self-contained-html
  env:
    BOOMI_USER: ${{ secrets.BOOMI_USER }}
    BOOMI_PASSWORD: ${{ secrets.BOOMI_PASSWORD }}
    BOOMI_ACCOUNT: ${{ secrets.BOOMI_ACCOUNT }}
```
