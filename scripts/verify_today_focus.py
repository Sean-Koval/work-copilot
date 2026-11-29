"""Verify Today focus with a temporary fictional demo and a headless Chromium browser."""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener


class Blocked(RuntimeError):
    """The verification environment is unavailable."""


_LOOPBACK = build_opener(ProxyHandler({}))
_CHECKOUT = Path(__file__).resolve().parents[1]


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def loopback_port():
    try:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            address = listener.getsockname()
            with socket.create_connection(address, timeout=2):
                return address[1]
    except OSError as exc:
        raise Blocked(f"Loopback TCP is unavailable: {exc}") from exc


@contextmanager
def chromium():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise Blocked("Python Playwright is unavailable. Install it in the active environment.") from exc

    executable = Path(os.getenv("CHROMIUM", "/usr/bin/chromium")).expanduser()
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise Blocked(f"Chromium is missing or not executable at {executable}. Set CHROMIUM to its executable path.")
    try:
        playwright = sync_playwright().start()
    except Exception as exc:
        raise Blocked(f"Could not start Playwright: {exc}") from exc
    try:
        try:
            browser = playwright.chromium.launch(
                executable_path=str(executable.resolve()), args=["--no-proxy-server"]
            )
        except Exception as exc:
            raise Blocked(f"Could not launch Chromium at {executable}: {exc}") from exc
        try:
            yield browser
        finally:
            browser.close()
    finally:
        playwright.stop()


@contextmanager
def server(root, url, port):
    environment = {key: value for key, value in os.environ.items()
                   if not key.upper().startswith("WORK_COPILOT_") and key.upper() != "PYTHONPATH"}
    environment["PYTHONPATH"] = str(_CHECKOUT)
    with (root / "server.log").open("w+") as log:
        proc = subprocess.Popen(
            [sys.executable, "-m", "work_copilot", "--timezone", "UTC",
             "--data-dir", str(root), "demo", "--port", str(port)],
            stdout=log, stderr=subprocess.STDOUT, env=environment, cwd=_CHECKOUT,
        )
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    break
                # Only probe after this child confirms it owns the ephemeral listener.
                if f"Uvicorn running on {url}" not in (root / "server.log").read_text():
                    time.sleep(0.1)
                    continue
                try:
                    with _LOOPBACK.open(url + "/api/state", timeout=1) as response:
                        if response.status == 200:
                            break
                except URLError:
                    time.sleep(0.1)
            else:
                log.seek(0)
                raise RuntimeError(f"The demo did not become ready:\n{log.read()}")
            if proc.poll() is not None:
                log.seek(0)
                diagnostic = log.read()
                if "address already in use" in diagnostic.lower():
                    raise Blocked(f"Loopback port {port} became unavailable")
                raise RuntimeError(f"The demo exited during startup:\n{diagnostic}")
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def open_today(browser, url):
    context = browser.new_context()
    context.route("**/*", lambda route: route.continue_()
                  if route.request.url.startswith(url + "/") else route.abort())
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url + "/#today")
    return context, page, errors


def verify(browser, port):
    from playwright.sync_api import expect
    run_day = datetime.now(timezone.utc).date()
    url = f"http://127.0.0.1:{port}"
    demo_title = "Reply to Maya on Atlas release readiness"
    fixture_title = "Review fictional launch checklist"
    expected_order = [fixture_title, demo_title]

    with TemporaryDirectory(prefix="copilot-today-") as temp:
        root = Path(temp)
        with server(root, url, port):
            context, page, errors = open_today(browser, url)
            expect(page.locator(".plan-item h3")).to_have_text([demo_title])
            page.get_by_role("button", name="Track waiting / action").click()
            track = page.get_by_role("dialog")
            track.get_by_label("What needs attention?").fill(fixture_title)
            track.get_by_label("Stable intent key").fill("fixture-launch-checklist")
            track.get_by_label("Project").select_option("atlas")
            track.get_by_label("State").select_option("open")
            with page.expect_response(lambda r: r.url.endswith("/api/obligations") and
                                      r.request.method == "POST") as added:
                track.get_by_role("button", name="Track locally").click()
            require(added.value.ok, f"Could not create the fixture action: {added.value.status}")
            new_id = added.value.json()["id"]
            expect(track).not_to_be_visible()

            page.get_by_role("button", name="Choose today’s focus").click()
            focus = page.get_by_role("dialog")
            focus.get_by_label("Focus 1").select_option(value=new_id)
            focus_two = focus.get_by_label("Focus 2")
            demo_id, = focus_two.select_option(label=f"Atlas launch · {demo_title}")
            with page.expect_response(lambda r: r.url.endswith("/api/priorities") and
                                      r.request.method == "POST") as saved:
                focus.get_by_role("button", name="Pin focus for today").click()
            require(saved.value.status == 200, f"Pinning returned HTTP {saved.value.status}")
            plan = saved.value.json()
            if datetime.now(timezone.utc).date() != run_day:
                raise Blocked("UTC date changed during the run. Retry to verify the same-day pin.")
            require(plan["date"] == run_day.isoformat(), f"Pin was saved for the wrong UTC day: {plan['date']}")
            require(plan["kind"] == "pinned" and plan["priorities"] == [new_id, demo_id],
                    f"Pin response did not preserve the chosen order: {plan}")
            expect(page.locator(".plan-item h3")).to_have_text(expected_order)
            require(not errors, f"Browser JavaScript errors: {errors}")
            print(f"PASS browser pin POST 200, plan revision {plan['revision']}, visible order {expected_order}")
            context.close()

        with closing(sqlite3.connect((root / "copilot.db").as_uri() + "?mode=ro", uri=True)) as db:
            row = db.execute("SELECT payload FROM plans WHERE day=?", (plan["date"],)).fetchone()
            require(row is not None, f"No SQLite plan persisted for {plan['date']}")
            stored = json.loads(row[0])
            require(stored["kind"] == "pinned" and stored["priorities"] == plan["priorities"],
                    f"SQLite plan did not preserve the pinned order: {stored}")
            print(f"PASS stopped-server SQLite plans row matches pinned POST for {plan['date']}")

        with server(root, url, port):
            context, page, errors = open_today(browser, url)
            response = context.request.get(url + "/api/state")
            require(response.ok, f"Post-restart state returned HTTP {response.status}")
            restored = response.json()["today"]
            if datetime.now(timezone.utc).date() != run_day:
                raise Blocked("UTC date changed during the run. Retry to verify the same-day pin.")
            require(restored["date"] == plan["date"] and restored["kind"] == "pinned"
                    and restored["priorities"] == plan["priorities"],
                    f"Restarted demo did not return the same pinned plan: {restored}")
            expect(page.locator(".plan-item h3")).to_have_text(expected_order)
            require(not errors, f"Browser JavaScript errors: {errors}")
            print("PASS fresh browser context after process restart renders same pinned order")
            context.close()
    require(not root.exists(), "Temporary fixture data was not removed")


def main():
    try:
        port = loopback_port()
        with chromium() as browser:
            verify(browser, port)
    except Blocked as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print("PASS: Today focus persisted in order after restart. Temporary fixture data removed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
