"""Thin wrapper around the Boomi AtomSphere Platform API.

Docs: https://help.boomi.com/  (Platform API / AtomSphere API)
Auth: HTTP Basic with username + password, or an API token where the
username is "BOOMI_TOKEN.<email>" and the password is the token value.

All methods return parsed JSON (the API is asked for JSON via Accept header).
"""
from __future__ import annotations

import time
from typing import Any, Optional

import requests


class BoomiError(RuntimeError):
    pass


class BoomiClient:
    def __init__(
        self,
        base_url: str,
        account_id: str,
        username: str,
        password: str,
        timeout: int = 30,
    ) -> None:
        if not all([base_url, account_id, username, password]):
            raise BoomiError("Missing AtomSphere credentials/account/base_url")
        self.base_url = base_url.rstrip("/")
        self.account_id = account_id
        self.timeout = timeout
        self.session = requests.Session()
        self.session.auth = (username, password)
        self.session.headers.update(
            {"Accept": "application/json", "Content-Type": "application/json"}
        )

    # --- low level -----------------------------------------------------
    def _url(self, path: str) -> str:
        return f"{self.base_url}/api/rest/v1/{self.account_id}/{path.lstrip('/')}"

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        resp = self.session.request(
            method, self._url(path), timeout=self.timeout, **kwargs
        )
        if resp.status_code >= 400:
            raise BoomiError(
                f"{method} {path} -> {resp.status_code}: {resp.text[:500]}"
            )
        if resp.text:
            return resp.json()
        return None

    # --- query helper --------------------------------------------------
    def query(self, object_type: str, expression: Optional[dict] = None) -> list[dict]:
        """POST /<Object>/query with an optional QueryFilter expression."""
        body: dict[str, Any] = {}
        if expression:
            body = {"QueryFilter": {"expression": expression}}
        data = self._request("POST", f"{object_type}/query", json=body)
        if not data:
            return []
        return data.get("result", []) or []

    @staticmethod
    def eq(property_name: str, value: str) -> dict:
        return {
            "operator": "EQUALS",
            "property": property_name,
            "argument": [value],
        }

    # --- domain helpers ------------------------------------------------
    def get_atom(self, atom_id: str) -> Optional[dict]:
        """Returns Atom record (includes 'status': ONLINE/OFFLINE)."""
        results = self.query("Atom", self.eq("id", atom_id))
        return results[0] if results else None

    def list_environments(self) -> list[dict]:
        return self.query("Environment")

    def get_environment(self, environment_id: str) -> Optional[dict]:
        results = self.query("Environment", self.eq("id", environment_id))
        return results[0] if results else None

    def atom_attachments(self, atom_id: str) -> list[dict]:
        """EnvironmentAtomAttachment records for an atom (which env it's in)."""
        return self.query(
            "EnvironmentAtomAttachment", self.eq("atomId", atom_id)
        )

    def deployed_packages(self, environment_id: str) -> list[dict]:
        return self.query(
            "DeployedPackage", self.eq("environmentId", environment_id)
        )

    def environment_extensions(self, environment_id: str) -> Optional[dict]:
        try:
            return self._request(
                "GET", f"EnvironmentExtensions/{environment_id}"
            )
        except BoomiError:
            return None

    # --- execution -----------------------------------------------------
    def execute_process(self, atom_id: str, process_id: str) -> str:
        """Triggers ExecutionRequest; returns requestId."""
        body = {
            "atomId": atom_id,
            "processId": process_id,
        }
        data = self._request("POST", "ExecutionRequest", json=body)
        request_id = (data or {}).get("requestId") or (data or {}).get("requestUUID")
        if not request_id:
            raise BoomiError(f"No requestId in ExecutionRequest response: {data}")
        return request_id

    def execution_records(self, process_id: str, since_iso: str) -> list[dict]:
        expr = {
            "operator": "and",
            "nestedExpression": [
                self.eq("processId", process_id),
                {
                    "operator": "GREATER_THAN_OR_EQUAL",
                    "property": "executionTime",
                    "argument": [since_iso],
                },
            ],
        }
        return self.query("ExecutionRecord", expr)

    def wait_for_execution(
        self, process_id: str, since_iso: str, timeout: int = 300, poll: int = 10
    ) -> Optional[dict]:
        """Polls ExecutionRecord until a record for the process appears & finishes."""
        deadline = time.time() + timeout
        last: Optional[dict] = None
        while time.time() < deadline:
            records = self.execution_records(process_id, since_iso)
            if records:
                last = records[0]
                status = (last.get("status") or "").upper()
                if status in {"COMPLETE", "ERROR", "ABORTED", "DISCARDED"}:
                    return last
            time.sleep(poll)
        return last
