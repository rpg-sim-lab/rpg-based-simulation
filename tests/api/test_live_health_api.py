import hashlib
import os
import socket
import subprocess
import sys

import pytest
import requests

from tests.api.server_readiness import wait_for_server_ready

_TEST_CLIENT_ID = "live-health-api-test-client"
_TEST_RAW_KEY = "live-health-api-test-key"
_TEST_KEY_HASH = hashlib.sha256(_TEST_RAW_KEY.encode("utf-8")).hexdigest()
_LOG_TAIL_LINES = 40


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

@pytest.mark.anyio
async def test_live_health_api_suite(tmp_path):
    """Exhaustively verify Live Health, Observatory UI, and redirection endpoints."""
    port = _free_port()
    env = os.environ.copy()
    env["SIM_OBS_MODE"] = "DEBUG"
    env["RPG_API_KEY_HASHES"] = f"{_TEST_CLIENT_ID}:{_TEST_KEY_HASH}"
    # TCK-20260926-LIVE-HEALTH-COUNTER-SHARED-SINGLETON: the live-ticking engine's own telemetry
    # and this test's manual /test/publish_event anomalies land in the same process-wide
    # LiveAnomalyCounter singleton. "null" drops the engine's own events before they reach it
    # (NullEventStreamAdapter), without affecting this test's injections, which call
    # LiveEventPublisher directly and never go through this backend at all.
    env["SIM_STREAM_BACKEND"] = "null"
    headers = {"X-API-Key": _TEST_RAW_KEY}

    env["PYTHONUNBUFFERED"] = "1"  # so the log holds the server's startup lines when the test fails
    log_path = tmp_path / "uvicorn_health_obs.log"
    log_file = log_path.open("w")

    # Start the V2 API server uvicorn subprocess
    cmd = [sys.executable, "-m", "src", "serve", "--port", str(port), "--log-level", "INFO"]
    server = subprocess.Popen(cmd, env=env, stdout=log_file, stderr=log_file)

    try:
        wait_for_server_ready(server, port)

        # 1. Test GET /api/v1/observability/live/health default response
        url_health = f"http://127.0.0.1:{port}/api/v1/observability/live/health"
        resp = requests.get(url_health, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "health_state" in data
        assert "counters" in data
        assert "reasons" in data

        # Initially, since engine is initializing: health should be UNKNOWN, HEALTHY, or DEGRADED depending on status
        assert data["health_state"] in ("UNKNOWN", "HEALTHY", "DEGRADED")

        # 2. Test GET /api/v1/observability/ui serves the HTML dashboard
        url_ui = f"http://127.0.0.1:{port}/api/v1/observability/ui"
        resp_ui = requests.get(url_ui, headers=headers)
        assert resp_ui.status_code == 200
        assert "text/html" in resp_ui.headers.get("content-type", "")
        assert "V2 Simulation Live Observatory" in resp_ui.text
        assert "LIVE DEVELOPER OBSERVATORY" in resp_ui.text

        # 3. Test Redirects
        # 3a. /observability/ui redirect
        url_redirect1 = f"http://127.0.0.1:{port}/observability/ui"
        resp_red1 = requests.get(url_redirect1, headers=headers, allow_redirects=False)
        assert resp_red1.status_code in (302, 307)
        assert resp_red1.headers.get("location") == "/api/v1/observability/ui"

        # 3b. /api/v1/observability/live/ui redirect
        url_redirect2 = f"http://127.0.0.1:{port}/api/v1/observability/live/ui"
        resp_red2 = requests.get(url_redirect2, headers=headers, allow_redirects=False)
        assert resp_red2.status_code in (302, 307)
        assert resp_red2.headers.get("location") == "/api/v1/observability/ui"

        # 4. Trigger anomalies and check live health counter updates
        url_publish = f"http://127.0.0.1:{port}/api/v1/test/publish_event"

        # Publish navigation stuck anomaly
        payload_stuck = {
            "event_type": "NavigationStuck",
            "event_category": "anomaly",
            "severity": "WARNING",
            "message": "Actor stuck in rock"
        }
        res_pub1 = requests.post(url_publish, json=payload_stuck, headers=headers)
        assert res_pub1.status_code == 200

        # Publish hard law violation anomaly
        payload_law = {
            "event_type": "InvariantViolation",
            "event_category": "hard_law",
            "severity": "ERROR",
            "message": "Hard law constraint broken!"
        }
        res_pub2 = requests.post(url_publish, json=payload_law, headers=headers)
        assert res_pub2.status_code == 200

        # Re-fetch health and confirm counters updated and health transitioned to CRITICAL
        resp_health_after = requests.get(url_health, headers=headers)
        assert resp_health_after.status_code == 200
        health_data = resp_health_after.json()
        
        assert health_data["counters"]["navigation_stuck_count"] == 1
        assert health_data["counters"]["hard_law_violation_count"] == 1
        assert health_data["health_state"] == "CRITICAL"
        assert "Critical hard law violation" in "".join(health_data["reasons"])

    except BaseException as exc:
        tail = "\n".join(log_path.read_text(errors="replace").splitlines()[-_LOG_TAIL_LINES:])
        exc.add_note(f"server log tail ({log_path}):\n{tail}")
        raise
    finally:
        server.kill()
        server.wait()
        log_file.close()
