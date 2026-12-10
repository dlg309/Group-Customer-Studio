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


def test_flask_receipt_print(page, dashboard_url, store):
    request_id = store.submit("Osprey", 3)
    for _ in range(24):
        store.transition(request_id, "approved")
        store.transition(request_id, "pending")
    store.transition(request_id, "approved")
    page.goto(urljoin(dashboard_url, f"/shifts/requests/{request_id}"))
    print_button = page.get_by_role("button", name="Print / Save as PDF")
    calendar = page.get_by_role("link", name="Download shift (.ics)")
    expect(calendar).to_be_visible()
    page.evaluate(
        "window.print = () => document.body.setAttribute('data-printed', 'yes')"
    )
    print_button.press("Enter")
    expect(page.locator("body")).to_have_attribute("data-printed", "yes")

    page.emulate_media(media="print")
    expect(print_button).to_be_hidden()
    expect(calendar).to_be_hidden()
    expect(page.get_by_role("navigation", name="Main navigation")).to_be_hidden()
    expect(page.get_by_role("link", name="Back to request a shift")).to_be_hidden()
    expect(page.get_by_role("heading", name=f"Request #{request_id}")).to_be_visible()
    status = page.get_by_role("region", name="Current status")
    for detail in (
        "Osprey",
        "Supply sorting",
        "Harbor Donation Center",
        "Eastern time",
        "A place is reserved",
    ):
        expect(status).to_contain_text(detail)
    expect(page.get_by_role("region", name="Status progression")).to_be_visible()
    history = page.get_by_role("region", name="Status history")
    expect(history.locator("time")).to_have_count(50)
    expect(history.get_by_role("listitem").last).to_contain_text(
        "Pending review → Confirmed"
    )
    assert page.pdf(format="Letter").count(b"/Type /Page\n") > 1


@pytest.mark.parametrize("width", [390, 1280])
def test_weekly_calendar_lanes_keyboard_and_persistence(page, dashboard_url, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(dashboard_url)
    calendar = page.get_by_role("region", name="Weekly schedule")
    calendar.get_by_role("button", name="Next week").press("Enter")
    if width == 390:
        calendar.get_by_label("Show day").select_option("1")
    finch = calendar.get_by_role("button").filter(has_text="Finch")
    puffin = calendar.get_by_role("button").filter(has_text="Puffin")
    first, second = finch.bounding_box(), puffin.bounding_box()
    assert first["y"] == second["y"]
    assert first["x"] + first["width"] <= second["x"]
    assert finch.get_attribute("data-color") != puffin.get_attribute("data-color")
    finch.focus()
    page.keyboard.press("Enter")
    expect(calendar.locator(".week-details")).to_contain_text("Pending review")
    calendar.get_by_role("button", name="Next week").press("Enter")
    expect(calendar.get_by_text("No active requests this week.")).to_be_visible()
    calendar.get_by_role("button", name="Previous week").press("Enter")
    expect(finch).to_be_visible()
    page.get_by_role("button", name="Confirm Finch", exact=True).click()
    page.get_by_role("button", name="Decline Puffin", exact=True).click()
    expect(page.get_by_role("status")).to_contain_text("declined")
    page.reload()
    calendar.get_by_role("button", name="Next week").press("Enter")
    if width == 390:
        calendar.get_by_label("Show day").select_option("1")
    expect(finch).to_contain_text("Confirmed")
    expect(puffin).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("width", [320, 390, 768, 1280, 1440])
def test_flask_planning_workspace(page, dashboard_url, width):
    page.set_viewport_size({"width": width, "height": 900})
    base = dashboard_url.replace("/coordinator/", "/planning/")
    page.goto(base + "volunteer/")
    page.locator('input[name="day"]').first.check()
    expect(page.locator("[data-selection-summary]")).to_have_text("1 selected · 3h")
    page.get_by_label("Full name").fill("Plover")
    page.get_by_role("button", name="Request selected shifts").click()
    expect(page.get_by_text("#5 · Plover")).to_be_visible()
    page.get_by_role("link", name="Coordinator planner").click()
    row = page.get_by_role("article", name="Request 5", exact=True)
    proposal = row.get_by_label("Alternative shift")
    expect(proposal).to_be_visible()
    assert proposal.evaluate(
        "(node) => node.getBoundingClientRect().right <= node.closest('article').getBoundingClientRect().right + 1"
    )
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    proposal.select_option("3")
    row.get_by_role("button", name="Send Proposal").click()
    page.get_by_role("link", name="Volunteer planner").click()
    row = page.get_by_role("article", name="Request 5", exact=True)
    expect(row.get_by_text("Original shift", exact=True)).to_be_visible()
    expect(row.get_by_text("Proposed shift", exact=True)).to_be_visible()
    row.get_by_role("button", name="That works for me", exact=True).click()
    expect(page.get_by_role("article", name="Request 6", exact=True)).to_contain_text(
        "Supply sorting"
    )
    page.get_by_role("link", name="Coordinator planner").click()
    page.get_by_role("article", name="Request 6", exact=True).get_by_role(
        "button", name="Approve"
    ).click()
    page.get_by_role("link", name="Volunteer planner").click()
    expect(page.get_by_role("article", name="Request 6", exact=True)).to_contain_text(
        "You're confirmed!"
    )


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


def test_intake_receipt_and_stale_decision(page, dashboard_url):
    intake_url = dashboard_url.replace("/coordinator/", "/shifts/")
    page.goto(intake_url)
    page.get_by_role("link", name="Request a shift").click()
    page.get_by_label("Volunteer Name").fill("Osprey")
    page.get_by_role("radio", name="Supply sorting").check()
    page.get_by_role("button", name="Submit request").click()
    page.get_by_role("link", name="View request status", exact=True).click()
    receipt_url = page.url
    expect(page.get_by_text("Pending review · Current", exact=True)).to_be_visible()
    page.get_by_role("link", name="Coordinator dashboard").click()
    supply = page.get_by_role("article", name="Supply sorting")
    expect(supply).to_contain_text("0 / 2 spots filled")
    expect(supply).to_contain_text("1 pending review")
    stale = page.context.new_page()
    stale.goto(dashboard_url)
    page.get_by_role("button", name="Confirm Osprey").click()
    notice = page.get_by_role("status")
    expect(notice).to_contain_text("confirmed")
    expect(notice.get_by_role("link")).to_have_count(0)
    notice.get_by_role("button", name="Dismiss confirmation").click()
    expect(notice).to_have_count(0)
    expect(supply).to_contain_text("1 / 2 spots filled")
    with stale.expect_response(lambda r: "/transition" in r.url) as refusal:
        stale.get_by_role("button", name="Decline Osprey").click()
    assert refusal.value.status == 409
    expect(stale.get_by_role("alert")).to_contain_text("changed since you opened it")
    page.get_by_role("link", name="Confirmed (1)", exact=True).click()
    row = page.get_by_role("listitem").filter(has_text="Osprey")
    expect(row).to_contain_text("Move to Pending")
    expect(row.locator("time")).to_have_count(2)
    page.goto(receipt_url)
    expect(page.get_by_text("Confirmed · Current", exact=True)).to_be_visible()


@pytest.mark.parametrize("width", [320, 1280])
def test_intake_status_link_keyboard_without_javascript(dashboard_url, browser, width):
    intake_url = urljoin(dashboard_url, "/shifts/")
    context = browser.new_context(
        java_script_enabled=False, viewport={"width": width, "height": 844}
    )
    try:
        page = context.new_page()
        page.goto(intake_url)
        page.get_by_role("radio", name="Supply sorting").check()
        page.get_by_label("Volunteer Name").fill("Osprey")
        page.get_by_role("button", name="Submit request", exact=True).click()

        expect(page).to_have_url(intake_url)
        notice = page.get_by_role("status")
        expect(notice).to_contain_text("Request #5 submitted for Supply sorting")
        link = notice.get_by_role("link", name="View request status", exact=True)
        expect(link).to_have_attribute("href", "/shifts/requests/5")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
        page.keyboard.press("Enter")
        page.keyboard.press("Tab")
        expect(link).to_be_focused()
        expect(link).to_have_css("outline-style", "solid")
        page.keyboard.press("Enter")
        expect(page.get_by_role("heading", name="Request #5")).to_be_visible()
        expect(page.get_by_text("Osprey", exact=True)).to_be_visible()
        expect(page.get_by_text("Pending review · Current", exact=True)).to_be_visible()
        page.goto(intake_url)
        expect(link).to_have_count(0)
    finally:
        context.close()


@pytest.mark.parametrize("width", [320, 1280])
def test_receipt_layout_and_keyboard_return(page, dashboard_url, store, width):
    label = "W" * 40
    request_id = store.submit(label, 3)
    store.transition(request_id, "approved")
    store.transition(request_id, "pending")
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(urljoin(dashboard_url, f"/shifts/requests/{request_id}"))

    expect(page.get_by_role("heading", name=f"Request #{request_id}")).to_be_visible()
    expect(page.get_by_text(label, exact=True)).to_be_visible()
    status = page.get_by_role("region", name="Current status")
    expect(status).to_contain_text("Sun, Dec 13 · 1:00 PM – 4:00 PM Eastern time")
    expect(status).to_contain_text("Harbor Donation Center")
    steps = page.get_by_role("region", name="Status progression")
    current = steps.locator('[aria-current="step"]')
    expect(current).to_contain_text("Pending review · Current")
    expect(current).to_contain_text("Request reopened.")
    expect(
        page.get_by_text("It is awaiting another decision.", exact=False)
    ).to_be_visible()
    pending, decision = steps.get_by_role("listitem").all()
    assert (decision.bounding_box()["y"] > pending.bounding_box()["y"]) == (
        width == 320
    )
    history = page.get_by_role("region", name="Status history")
    expect(history.locator("time")).to_have_count(3)
    expect(history).to_contain_text("Request reopened · Confirmed → Pending review")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    store.transition(request_id, "rejected")
    page.reload()
    expect(current).to_contain_text("Declined · Current")
    expect(history.locator("time")).to_have_count(4)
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


@pytest.mark.parametrize("width", [320, 390, 767, 768, 1024, 1280])
def test_intake_keyboard_layout_and_error_recovery(page, dashboard_url, width):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(dashboard_url.replace("/coordinator/", "/shifts/"))
    cards = page.locator(".shift-option")
    expect(cards).to_have_count(3)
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
