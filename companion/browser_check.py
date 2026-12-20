"""Compare a live browser with the native read-only client on a fresh fixture."""
from contextlib import closing
from hashlib import sha256
from http.server import HTTPServer
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from smoke import EXE, ROOT, PORT, ORIGIN, TestHandler, MockGrant, init, web, check


def compare(server, browser, evidence):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(ORIGIN)
    expect(page.locator("#site")).to_contain_text("norte · Plano vigente R4")
    expect(page.locator("#alertList button")).to_have_count(0)
    print("Chrome", browser.version, "Norte R4")
    check(server, [], 200, ["Norte", "EL-01", "vigente R4", "Sin alertas pendientes"])
    page.goto(ORIGIN + "/?plan=EL-01&rev=R3")
    expect(page.locator("#pause")).to_be_visible()
    expect(page.locator("#context")).to_contain_text("En uso: R3 · Aprobada: R4")
    issue = "EL-01/R3/R4"
    expect(page.locator("#alerts")).to_contain_text(issue)
    assert [row["id"] for row in web("read")["pauses"]] == [issue]
    check(server, [], 200, ["vigente R4", issue, "Pendiente", "Sin captura vinculada"])
    if evidence:
        page.screenshot(path=evidence / "review.png")
    page.locator("#dismiss").click()
    page.locator('[data-panel="home"]').click()
    page.locator("#alerts button").click()
    expect(page.locator("#alerts")).to_contain_text("Acuse registrado")
    expect(page.locator("#confirmPlan")).to_be_disabled()
    page.locator("#alertList button").click()
    expect(page.locator("#queued")).to_contain_text("Acuse registrado")
    expect(page.locator("#pause")).to_be_visible()
    check(server, [], 200, [issue, "Acuse registrado", "Pausa: requiere revision"])
    if evidence:
        page.screenshot(path=evidence / "ack.png")
    assert not errors, errors
    page.close()


def main():
    if os.name != "nt" or sha256(EXE.read_bytes()).hexdigest() != (ROOT / "SHA256.txt").read_text().split()[0]:
        raise RuntimeError("Requires a verified local Windows package")
    evidence = os.getenv("SENTRY_EVIDENCE")
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        path = Path(tmp) / "web.sqlite3"
        with closing(sqlite3.connect(path)) as db:
            db.executescript((ROOT / "fixture.sql").read_text(encoding="utf-8"))
            init(db)
        with HTTPServer(("127.0.0.1", PORT), TestHandler) as server:
            server.db, server.origin, server.actor = str(path), ORIGIN, "luz"
            server.allowed_actions = {"read", "open", "ack"}
            server.grant, server.seen = MockGrant(actor="luz"), []
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
                compare(server, browser, Path(evidence) if evidence else None)
                browser.close()
            finally:
                server.shutdown()
                thread.join()
    print("PASS Windows + Chrome, QR R3, R4 current, acknowledged and paused")


if __name__ == "__main__":
    main()
