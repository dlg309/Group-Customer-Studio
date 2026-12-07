from threading import Thread
from urllib.parse import urljoin

import pytest
from playwright.sync_api import expect
from werkzeug.serving import make_server


@pytest.fixture
def dashboard_url(app):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/coordinator/"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


@pytest.mark.parametrize("width", [390, 1280])
def test_review_queue(page, dashboard_url, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(dashboard_url)
    pantry = page.get_by_role("article", name="Pantry packing")
    expect(pantry).to_contain_text("2 / 2 places open")
    expect(pantry).to_contain_text("0 confirmed · 3 pending")
    for name in ("Finch", "Puffin"):
        page.get_by_role("button", name=f"Confirm {name}").click()
        expect(page.get_by_role("status")).to_contain_text("confirmed")
    expect(pantry).to_contain_text("0 / 2 places open")
    expect(pantry.get_by_text("Full", exact=True)).to_be_visible()
    with page.expect_response(lambda r: "/requests/3/transition" in r.url) as rejected:
        page.get_by_role("button", name="Confirm Tern").click()
    assert rejected.value.status == 409
    expect(page.get_by_role("alert")).to_contain_text("still pending")
    page.get_by_role("button", name="Decline Tern").click()
    page.get_by_role("button", name="Decline Heron").click()
    expect(page.get_by_text("No requests pending review.")).to_be_visible()
    for label, names in [
        ("Confirmed", ["Finch", "Puffin"]),
        ("Declined", ["Tern", "Heron"]),
        ("All", ["Finch", "Puffin", "Tern", "Heron"]),
    ]:
        page.get_by_role("link", name=label, exact=True).click()
        expect(page.get_by_role("listitem")).to_have_count(len(names))
        for name in names:
            expect(page.get_by_role("heading", name=name)).to_be_visible()
        expect(page.get_by_role("button")).to_have_count(0)
        expect(pantry).to_contain_text("2 confirmed · 0 pending")
    page.reload()
    expect(page.get_by_role("listitem")).to_have_count(4)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_intake_receipt_and_stale_decision(page, dashboard_url):
    page.goto(dashboard_url)
    page.get_by_role("link", name="Request a shift").click()
    page.get_by_label("Fictional volunteer label").fill("Osprey")
    page.get_by_role("radio", name="Supply sorting").check()
    page.get_by_role("button", name="Submit request").click()
    receipt_url = page.url
    expect(page.get_by_text("Pending review", exact=True)).to_be_visible()
    page.get_by_role("link", name="Coordinator dashboard").click()
    supply = page.get_by_role("article", name="Supply sorting")
    expect(supply).to_contain_text("2 / 2 places open")
    expect(supply).to_contain_text("1 pending review")
    stale = page.context.new_page()
    stale.goto(dashboard_url)
    page.get_by_role("button", name="Confirm Osprey").click()
    expect(page.get_by_role("status")).to_contain_text("confirmed")
    expect(supply).to_contain_text("1 / 2 places open")
    with stale.expect_response(lambda r: "/transition" in r.url) as refusal:
        stale.get_by_role("button", name="Decline Osprey").click()
    assert refusal.value.status == 409
    expect(stale.get_by_role("alert")).to_contain_text("already confirmed")
    page.get_by_role("link", name="Confirmed", exact=True).click()
    row = page.get_by_role("listitem").filter(has_text="Osprey")
    expect(row).to_contain_text("Decision final")
    expect(row.locator("time")).to_be_visible()
    page.goto(receipt_url)
    expect(page.get_by_text("Confirmed", exact=True)).to_be_visible()


@pytest.mark.parametrize("width", [320, 1280])
def test_receipt_layout_and_keyboard_return(page, dashboard_url, store, width):
    label = "W" * 40
    request_id = store.submit(label, 3)
    store.transition(request_id, "rejected")
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(urljoin(dashboard_url, f"/shifts/requests/{request_id}"))

    expect(page.get_by_role("heading", name=f"Request #{request_id}")).to_be_visible()
    expect(page.get_by_text(label, exact=True)).to_be_visible()
    steps = page.get_by_role("region", name="Status progression")
    expect(steps.locator('[aria-current="step"]')).to_contain_text("Declined · Current")
    pending, decision = steps.get_by_role("listitem").all()
    assert (decision.bounding_box()["y"] > pending.bounding_box()["y"]) == (
        width == 320
    )
    history = page.get_by_role("region", name="Status history")
    expect(history.locator("time")).to_have_count(2)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
    page.keyboard.press("Enter")
    page.keyboard.press("Tab")
    back = page.get_by_role("link", name="Back to request a shift")
    expect(back).to_be_focused()
    expect(back).to_have_css("outline-style", "solid")
    page.keyboard.press("Enter")
    expect(page.get_by_role("heading", name="Request a shift")).to_be_visible()


@pytest.mark.parametrize("width", [390, 1280])
def test_intake_keyboard_layout_and_error_recovery(page, dashboard_url, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(dashboard_url.replace("/coordinator/", "/shifts/"))
    cards = page.locator(".shift-option")
    expect(cards).to_have_count(3)
    first, second = (cards.nth(i).bounding_box() for i in range(2))
    if width == 390:
        assert second["x"] == first["x"] and second["y"] > first["y"]
    else:
        assert second["x"] > first["x"] and second["y"] == first["y"]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    for _ in range(4):
        page.keyboard.press("Tab")
    expect(page.get_by_role("radio", name="Pantry packing")).to_be_focused()
    expect(cards.first).to_have_css("outline-style", "solid")
    page.keyboard.press("ArrowRight")
    garden = page.get_by_role("radio", name="Garden crew")
    expect(garden).to_be_checked()
    page.keyboard.press("Tab")
    label = page.get_by_role("textbox", name="Fictional volunteer label")
    expect(label).to_be_focused()
    page.keyboard.type("   ")
    page.keyboard.press("Tab")
    with page.expect_navigation() as invalid:
        page.keyboard.press("Enter")
    assert invalid.value.status == 400
    expect(page.get_by_role("alert")).to_be_focused()
    expect(label).to_have_attribute("aria-invalid", "true")
    expect(label).to_have_accessible_description(
        "Use an invented label with 1–40 characters. "
        "Use a fictional volunteer label of 1 to 40 characters."
    )
    expect(label).to_have_value("   ")
    expect(garden).to_be_checked()
    page.keyboard.press("Tab")
    expect(garden).to_be_focused()
    page.keyboard.press("Tab")
    expect(label).to_be_focused()
    page.keyboard.press("Control+a")
    page.keyboard.type("Lark")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.get_by_text("Pending review", exact=True)).to_be_visible()
