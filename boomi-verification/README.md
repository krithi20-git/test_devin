# Boomi Verification Automation

Automated tests for the Boomi **Integration** and **API Gateway** post-installation
verification matrices. Two interchangeable runners are provided:

- **`pytest_suite/`** — Python + pytest. Full coverage incl. TCP/TLS probes, AtomSphere
  Platform API checks, and process execution. Best for CI and deep checks.
- **`postman/`** — Postman collection + Newman CLI. HTTP-level checks (API + gateway),
  good for teams already using Postman. (No raw socket/TLS-protocol probes.)

Both are **config/variable-driven** and contain **no hard-coded secrets**; anything not
configured is **skipped**, never failed, so partial environments still produce clean runs.

## Quick start

### pytest
```bash
cd pytest_suite
pip install -r requirements.txt
cp config.example.yaml config.yaml      # edit IDs / URLs
export BOOMI_USER=... BOOMI_PASSWORD=... BOOMI_ACCOUNT=...
pytest -m "not manual" --html=report.html --self-contained-html
```

### Newman
```bash
cd postman
npm install -g newman newman-reporter-htmlextra
# edit Boomi_Verification.postman_environment.json (non-secret IDs/URLs)
export BOOMI_USER=... BOOMI_PASSWORD=... BOOMI_ACCOUNT=...
./run_newman.sh
```

## Coverage & traceability
Test names/requests embed the matrix IDs (`TC-RT-01`, `TC-COM-04`, `TC-EXT-12`, ...) so
results map 1:1 to the test matrix spreadsheet. Inherently manual/visual cases
(mapping accuracy, WAF inspection, developer-portal listing) are included as
clearly-marked skipped placeholders to keep the matrix complete.

See each subfolder's `README.md` for details.
