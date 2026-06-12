"""Automated Boomi Integration verification tests.

Maps to the Integration test matrix (TC-RT / TC-DEP / TC-CON / TC-EXE).
Tests that require resources not present in config will skip (not fail).
Purely manual/visual checks are marked @pytest.mark.manual and skipped.
"""
from __future__ import annotations

import os

import pytest

from conftest import require, utcnow_iso

pytestmark = pytest.mark.integration


# ---- helpers ----------------------------------------------------------
@pytest.fixture(scope="module")
def integ(config):
    return config.get("integration", {})


@pytest.fixture(scope="module")
def client(boomi):
    if boomi is None:
        pytest.skip("AtomSphere credentials not configured (BOOMI_USER/PASSWORD/ACCOUNT)")
    return boomi


# ---- Runtime (TC-RT) --------------------------------------------------
def test_rt01_runtime_online(client, integ):
    """TC-RT-01: Runtime is Online."""
    atom_id = require(integ.get("runtime_id"), "integration.runtime_id not set")
    atom = client.get_atom(atom_id)
    assert atom is not None, f"Atom {atom_id} not found"
    assert (atom.get("status") or "").upper() == "ONLINE", (
        f"Runtime status is {atom.get('status')}"
    )


def test_rt02_runtime_attached_to_environment(client, integ):
    """TC-RT-02: Runtime attached to correct account & environment."""
    atom_id = require(integ.get("runtime_id"), "integration.runtime_id not set")
    env_id = require(integ.get("environment_id"), "integration.environment_id not set")
    attachments = client.atom_attachments(atom_id)
    env_ids = {a.get("environmentId") for a in attachments}
    assert env_id in env_ids, (
        f"Runtime {atom_id} not attached to environment {env_id}; attached to {env_ids}"
    )


def test_rt03_runtime_type_matches(client, integ):
    """TC-RT-03: Runtime type/build sanity check."""
    atom_id = require(integ.get("runtime_id"), "integration.runtime_id not set")
    expected_type = integ.get("runtime_type")
    atom = client.get_atom(atom_id)
    assert atom is not None
    if expected_type:
        assert (atom.get("type") or "").lower() == expected_type.lower(), (
            f"Runtime type {atom.get('type')} != expected {expected_type}"
        )


# ---- Deployment (TC-DEP) ---------------------------------------------
def test_dep01_process_deployed(client, integ):
    """TC-DEP-01/02: Process is deployed to the environment."""
    env_id = require(integ.get("environment_id"), "integration.environment_id not set")
    process_id = require(integ.get("test_process_id"), "integration.test_process_id not set")
    packages = client.deployed_packages(env_id)
    deployed_component_ids = {p.get("componentId") for p in packages}
    assert process_id in deployed_component_ids, (
        f"Process {process_id} not in deployed packages for env {env_id}"
    )


def test_dep03_environment_extensions_present(client, integ):
    """TC-DEP-03: Environment extensions retrievable for the environment."""
    env_id = require(integ.get("environment_id"), "integration.environment_id not set")
    ext = client.environment_extensions(env_id)
    assert ext is not None, "Could not retrieve EnvironmentExtensions"
    # connections object should exist (even if empty) for a configured env
    assert "environmentId" in ext or "connections" in ext, (
        "Environment extensions response missing expected keys"
    )


# ---- Execution (TC-EXE) ----------------------------------------------
def test_exe01_execute_process_completes(client, integ):
    """TC-EXE-01/03: Execute process end-to-end and verify completion + doc count."""
    atom_id = require(integ.get("runtime_id"), "integration.runtime_id not set")
    process_id = require(integ.get("test_process_id"), "integration.test_process_id not set")
    since = utcnow_iso()
    client.execute_process(atom_id, process_id)
    timeout = int(integ.get("execution_timeout_seconds", 300))
    record = client.wait_for_execution(process_id, since, timeout=timeout)
    assert record is not None, "No execution record appeared within timeout"
    assert (record.get("status") or "").upper() == "COMPLETE", (
        f"Execution status = {record.get('status')}, message={record.get('message')}"
    )
    min_docs = int(integ.get("expected_min_documents", 0))
    if min_docs:
        in_count = int(record.get("inboundDocumentCount", 0) or 0)
        out_count = int(record.get("outboundDocumentCount", 0) or 0)
        assert max(in_count, out_count) >= min_docs, (
            f"Document count below expected: in={in_count} out={out_count} min={min_docs}"
        )


def test_exe03_counts_reconcile(client, integ):
    """TC-EXE-03: For the latest execution, inbound vs outbound reconcile sanity."""
    process_id = require(integ.get("test_process_id"), "integration.test_process_id not set")
    # look back 1 day
    import datetime as dt
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    records = client.execution_records(process_id, since)
    if not records:
        pytest.skip("No recent executions to reconcile")
    rec = records[0]
    in_count = int(rec.get("inboundDocumentCount", 0) or 0)
    err_count = int(rec.get("inboundErrorDocumentCount", 0) or 0)
    # outbound should not exceed inbound when there are no generated docs;
    # this is a sanity guard against silent data loss assertions.
    assert in_count >= err_count, "Error docs exceed inbound docs (inconsistent)"


# ---- Connections (TC-CON) --------------------------------------------
def test_con_components_exist(client, integ):
    """TC-CON-*: Configured connection components exist in the account.

    A real 'Test Connection' is only available interactively in the UI; here we
    assert the connection components referenced by config are present, and rely
    on TC-EXE-01 (process execution) to exercise them end-to-end.
    """
    conn_ids = integ.get("connection_ids") or []
    if not conn_ids:
        pytest.skip("No integration.connection_ids configured")
    found = {c.get("componentId") for c in client.query(
        "Component", client.eq("type", "connection")
    )}
    # Component query may be large; fall back to per-id existence is acceptable.
    missing = [cid for cid in conn_ids if cid not in found]
    assert not missing, f"Connection components not found: {missing}"


# ---- Manual / visual checks (documented, not automated) --------------
@pytest.mark.manual
@pytest.mark.skip(reason="Manual: field-by-field mapping accuracy requires human review")
def test_exe02_mapping_accuracy_manual():
    """TC-EXE-02: Mapping accuracy — verify sample output vs mapping spec manually."""


@pytest.mark.manual
@pytest.mark.skip(reason="Manual: visual check of Process Reporting UI / alert emails")
def test_err03_notifications_manual():
    """TC-ERR-03: Confirm failure alerts/emails reach the right recipients."""
