"""Run the actual server and replay CLI, optionally with the Chrome workflow."""

import argparse
import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

from signaldesk.data import ROOT


def smoke(browser):
    with tempfile.TemporaryDirectory() as temp:
        env = dict(
            os.environ,
            SIGNAL_DB=str(Path(temp) / "smoke.db"),
            SIGNAL_MODE="offline",
            SLACK_ENABLED="false",
            USAGE_SECRET=secrets.token_hex(32),
            SIGNAL_URL="http://127.0.0.1:8000",
        )
        with httpx.Client(
            base_url=env["SIGNAL_URL"], trust_env=False, timeout=3
        ) as client:
            try:
                client.get("/")
            except httpx.ConnectError:
                pass
            else:
                raise SystemExit("Port 8000 is occupied. Stop the demo first.")
            server = subprocess.Popen(
                [sys.executable, "-m", "signaldesk"], cwd=ROOT, env=env
            )
            try:
                for _ in range(100):
                    if server.poll() is not None:
                        raise RuntimeError("Server exited early")
                    try:
                        client.get("/api/desk").raise_for_status()
                        break
                    except httpx.ConnectError:
                        time.sleep(0.1)
                else:
                    raise RuntimeError("Startup timed out")
                if browser:
                    subprocess.run(
                        ["node", "tests/browser.cjs"],
                        env=env,
                        cwd=ROOT,
                        check=True,
                        timeout=100,
                    )
                result = subprocess.run(
                    [sys.executable, "replay.py"],
                    env=env,
                    cwd=ROOT,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                print(result.stdout)
                assert result.stdout.splitlines() == [
                    '200 {"duplicate":false}',
                    '200 {"duplicate":true}',
                ]
                assert (
                    client.get("/api/desk").json()["items"][0]["metrics"]["current"][
                        "attempts"
                    ]
                    == 10005
                )
            finally:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", action="store_true")
    smoke(parser.parse_args().browser)
