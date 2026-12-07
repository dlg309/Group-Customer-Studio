from threading import Thread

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


@pytest.mark.parametrize("width", [390, 768, 1024, 1280])
def test_review_queue_and_capacity_override(page, dashboard_url, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(dashboard_url)
    pantry = page.get_by_role("article", name="Pantry packing")
    expect(pantry).to_contain_text("0 / 2 spots filled")
    expect(
        page.get_by_role("link", name="Pending review (4)", exact=True)
    ).to_be_visible()
    for name in ("Finch", "Puffin"):
        page.get_by_role("button", name=f"Confirm {name}", exact=True).click()
        expect(page.get_by_role("status")).to_contain_text("confirmed")
    expect(pantry).to_contain_text("2 / 2 spots filled")
    expect(pantry.get_by_text("Full", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Confirm Tern", exact=True)).to_have_count(0)
    row = page.get_by_role("listitem").filter(has_text="Tern")
    buttons = row.locator("button")
    first, second = (buttons.nth(i).bounding_box() for i in range(2))
    assert first["y"] == second["y"]
    page.get_by_role("button", name="Overbook Tern", exact=True).click()
    expect(page.get_by_role("heading", name="Overbook Pantry packing?")).to_be_visible()
    page.get_by_role("link", name="Cancel", exact=True).click()
    expect(pantry).to_contain_text("2 / 2 spots filled")
    page.get_by_role("button", name="Overbook Tern", exact=True).click()
    page.get_by_role("button", name="Confirm overbooking", exact=True).click()
    expect(pantry).to_contain_text("3 / 2 spots filled")
    expect(pantry.get_by_text("Overbooked", exact=True)).to_be_visible()
    page.get_by_role("link", name="Confirmed (3)", exact=True).click()
    page.get_by_role("button", name="Move Tern to pending", exact=True).click()
    expect(pantry).to_contain_text("2 / 2 spots filled")
    page.get_by_role("link", name="Pending review (2)", exact=True).click()
    page.get_by_role("button", name="Decline Tern", exact=True).click()
    page.get_by_role("button", name="Decline Heron", exact=True).click()
    expect(page.get_by_text("No requests pending review.", exact=True)).to_be_visible()
    page.get_by_role("link", name="Declined (2)", exact=True).click()
    page.get_by_role("button", name="Move Tern to pending", exact=True).click()
    expect(
        page.get_by_role("link", name="Pending review (1)", exact=True)
    ).to_be_visible()
    page.reload()
    expect(page.get_by_role("listitem")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("width", [320, 390, 767, 768, 1024, 1280])
def test_intake_validation_reset_and_queue(page, dashboard_url, width):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(dashboard_url.replace("/coordinator/", "/shifts/"))
    cards = page.locator(".shift-option")
    first, second = (cards.nth(i).bounding_box() for i in range(2))
    if width < 768:
        assert second["x"] == first["x"] and second["y"] > first["y"]
    else:
        assert second["x"] > first["x"] and second["y"] == first["y"]
        assert round(second["x"] - first["x"] - first["width"]) == 16
    submit = page.get_by_role("button", name="Submit request", exact=True)
    name = page.get_by_role("textbox", name="Volunteer Name", exact=True)
    expect(submit).to_be_disabled()
    name.fill("   ")
    page.get_by_role("radio", name="Supply sorting", exact=True).check()
    expect(submit).to_be_disabled()
    name.fill("Jamie Rivera")
    expect(submit).to_be_enabled()
    submit.click()
    expect(page.get_by_role("status")).to_contain_text(
        "submitted for Supply sorting. Pending coordinator review."
    )
    expect(name).to_have_value("")
    expect(page.locator('[name="shift_id"]:checked')).to_have_count(0)
    expect(submit).to_be_disabled()
    page.get_by_role("button", name="Dismiss confirmation", exact=True).click()
    expect(page.get_by_role("status")).to_have_count(0)
    page.get_by_role("link", name="Coordinator dashboard", exact=True).click()
    expect(page.get_by_role("link", name="All (5)", exact=True)).to_be_visible()
    row = page.get_by_role("listitem").filter(has_text="Jamie Rivera")
    expect(row).to_contain_text("Pending review")
    assert row.locator("time").get_attribute("title").endswith(" UTC")
    expect(row).to_contain_text("Submitted just now")
    stale = page.context.new_page()
    stale.goto(dashboard_url)
    page.get_by_role("button", name="Confirm Jamie Rivera", exact=True).click()
    supply = page.get_by_role("article", name="Supply sorting")
    expect(supply).to_contain_text("1 / 2 spots filled")
    stale.get_by_role("button", name="Decline Jamie Rivera", exact=True).click()
    expect(stale.get_by_role("alert")).to_contain_text("changed since you opened it")
    stale.close()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    cards = page.locator(".cards .card")
    first, second = (cards.nth(i).bounding_box() for i in range(2))
    assert (second["y"] > first["y"]) == (width < 768)


def test_intake_keyboard_and_server_error_recovery(page, dashboard_url):
    page.goto(dashboard_url.replace("/coordinator/", "/shifts/"))
    garden = page.get_by_role("radio", name="Garden crew", exact=True)
    for _ in range(5):
        page.keyboard.press("Tab")
    expect(garden).to_be_focused()
    expect(page.locator(".shift-option").first).to_have_css("outline-style", "solid")
    garden.press("Space")
    garden.press("Tab")
    name = page.get_by_role("textbox", name="Volunteer Name", exact=True)
    expect(name).to_be_focused()
    name.fill("Heron")
    page.get_by_role("button", name="Submit request", exact=True).click()
    expect(page.get_by_role("alert")).to_contain_text("already has an active request")
    expect(name).to_have_attribute("aria-invalid", "true")
    expect(garden).to_be_checked()
    name.fill("Taylor Brooks")
    page.get_by_role("button", name="Submit request", exact=True).click()
    expect(page.get_by_role("status")).to_contain_text("submitted for Garden crew")
