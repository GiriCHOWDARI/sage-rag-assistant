"""End-to-end verification of vendor_shims/ (the httpx-backed requests/
urllib3 stand-in) against the REAL zcatalyst-sdk package -- not a mock of
the SDK, the actual installed source under vendor_shims/zcatalyst_sdk_vendor.

This is the regression test for the deploy-time dependency substitution: it
proves requests.session()/.mount()/.request() and urllib3.util.retry.Retry
satisfy everything zcatalyst_sdk._http_client.HttpClient actually calls,
by running a real local HTTP server and making real requests through the
real SDK's request-building code (headers, params, json bodies, the
(connect, read) timeout tuple, and the status-code error path that raises
CatalystAPIError). It does NOT get run against a real Catalyst project
(none is reachable from this environment) -- that still needs a live
smoke test right after deploy.

This test manipulates sys.path/sys.modules for its own duration, so it
runs in an isolated subprocess rather than the main test process: the
venv here has no real `requests`/`urllib3` installed (verified), but
importing the shim into the main process would leave `requests` /
`urllib3` module objects in sys.modules for the rest of the suite.
"""
import subprocess
import sys
import textwrap
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VENDOR_SHIMS = REPO_ROOT / "vendor_shims"
SDK_VENDOR = VENDOR_SHIMS / "zcatalyst_sdk_vendor"
FIXTURES = Path(__file__).resolve().parent / "catalyst_shim_fixtures"

_SUBPROCESS_SCRIPT = textwrap.dedent(
    """
    import sys
    sys.path.insert(0, {vendor_shims!r})
    sys.path.insert(0, {sdk_vendor!r})
    sys.path.insert(0, {fixtures_parent!r})

    from catalyst_shim_fixtures.server import start as start_ok_server

    server, port = start_ok_server()
    base = f"http://127.0.0.1:{{port}}"

    from zcatalyst_sdk._http_client import HttpClient

    client = HttpClient(app=None, base_url=base)

    # GET with query params
    resp = client.request("GET", url=base + "/table/123/row", params={{"max_rows": 10}})
    assert resp.status_code == 200
    assert resp.response_json["method"] == "GET"
    assert resp.response_json["path"] == "/table/123/row?max_rows=10"

    # POST with a JSON body (insert_rows's actual call shape)
    resp2 = client.request("POST", url=base + "/table/123/row", json=[{{"Email": "a@example.com"}}])
    assert resp2.status_code == 200
    assert resp2.response_json["echo"] == [{{"Email": "a@example.com"}}]

    # PATCH (update_rows's call shape)
    resp3 = client.request("PATCH", url=base + "/table/123/row", json=[{{"ROWID": "1", "Role": "admin"}}])
    assert resp3.status_code == 200
    assert resp3.response_json["method"] == "PATCH"

    # DELETE
    resp4 = client.request("DELETE", url=base + "/table/123/row/1")
    assert resp4.status_code == 200

    print("ALL_OK")
    """
)

_SUBPROCESS_ERROR_SCRIPT = textwrap.dedent(
    """
    import sys
    sys.path.insert(0, {vendor_shims!r})
    sys.path.insert(0, {sdk_vendor!r})
    sys.path.insert(0, {fixtures_parent!r})

    from catalyst_shim_fixtures.server_err import start as start_err_server

    server, port = start_err_server()
    base = f"http://127.0.0.1:{{port}}"

    from zcatalyst_sdk._http_client import HttpClient
    from zcatalyst_sdk.exceptions import CatalystAPIError

    client = HttpClient(app=None, base_url=base)
    try:
        client.request("GET", url=base + "/table/999/row/1")
        print("FAIL_NO_EXCEPTION")
    except CatalystAPIError as e:
        assert e.code == "ROW_NOT_FOUND"
        print("ALL_OK")
    """
)


def _run(script: str) -> str:
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, (
        f"subprocess failed (exit {result.returncode}):\\n"
        f"stdout: {result.stdout}\\nstderr: {result.stderr}"
    )
    return result.stdout


def test_vendor_shim_satisfies_real_sdk_happy_paths():
    if not SDK_VENDOR.exists():
        import pytest
        pytest.skip("vendor_shims/zcatalyst_sdk_vendor not present (run pip install --target)")
    script = _SUBPROCESS_SCRIPT.format(
        vendor_shims=str(VENDOR_SHIMS),
        sdk_vendor=str(SDK_VENDOR),
        fixtures_parent=str(FIXTURES.parent),
    )
    out = _run(script)
    assert "ALL_OK" in out


def test_vendor_shim_propagates_real_sdk_error_path():
    if not SDK_VENDOR.exists():
        import pytest
        pytest.skip("vendor_shims/zcatalyst_sdk_vendor not present (run pip install --target)")
    script = _SUBPROCESS_ERROR_SCRIPT.format(
        vendor_shims=str(VENDOR_SHIMS),
        sdk_vendor=str(SDK_VENDOR),
        fixtures_parent=str(FIXTURES.parent),
    )
    out = _run(script)
    assert "ALL_OK" in out
