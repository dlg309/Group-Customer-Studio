from datetime import UTC, datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from os import environ
from threading import Thread

import pytest
from playwright.sync_api import expect


@pytest.fixture
def demo_url():
    if url := environ.get("HARBOR_PAGES_TEST_URL"):
        yield url
        return
    handler = partial(SimpleHTTPRequestHandler, directory="docs")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize("width", [320, 390, 768, 1280, 1440])
def test_demo_batch_and_change_proposal(page, demo_url, width):
    # Wednesday's two demo dates fall in one Monday–Sunday planning week.
    page.clock.set_fixed_time(datetime(2026, 12, 9, 12, tzinfo=UTC))
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(demo_url)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    sign_in(page, "volunteer")
    planner = page.get_by_role(
        "heading", name="Tell us when you can help", exact=True
    ).locator("..")
    planner.locator('input[name="day"]').first.check()
    planner.locator('input[name="day"]').last.check()
    planner.locator('input[name="activity"][value="1"]').check()
    planner.locator('input[name="activity"][value="3"]').check()
    selected = page.locator('#batch-form input[name="shift"]:checked')
    expect(selected).to_have_count(2)
    expect(page.locator(".recommendation-summary")).to_have_text("2 selected · 4h")
    planner.get_by_text("More preferences (optional)").click()
    planner.locator('input[name="goal"]').fill("2")
    expect(selected).to_have_count(1)
    planner.locator('input[name="goal"]').fill("4")
    expect(selected).to_have_count(2)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_label("Full name").fill("Sparrow")
    page.get_by_role("button", name="Request selected shifts").click()
    expect(page.get_by_role("heading", name="My Requests")).to_be_visible()
    expect(page.get_by_role("heading", name="Request #5")).to_be_visible()
    expect(page.get_by_role("heading", name="Request #6")).to_be_visible()

    page.get_by_role("button", name="Switch account").click()
    sign_in(page, "coordinator")
    settings = page.locator("#settings")
    expect(settings.locator("form").first).not_to_be_visible()
    calendar = page.get_by_role("region", name="Weekly schedule")
    event = calendar.get_by_role("button").filter(has_text="Finch")
    event.press("Enter")
    inspector = page.get_by_role("dialog", name="Request details")
    expect(inspector).to_contain_text("Recommended to meet required coverage")
    inspector.get_by_role("button", name="Close").press("Escape")
    expect(event).to_be_focused()
    expect(inspector).not_to_be_visible()
    page.get_by_role("link", name="Pending requests").click()
    queue = page.get_by_role("region", name="Request queue")
    item = queue.get_by_role("listitem").filter(has_text="REQUEST #5")
    proposal = item.get_by_label("Alternative shift")
    expect(proposal).to_be_visible()
    assert proposal.evaluate(
        "(node) => node.getBoundingClientRect().right <= node.closest('li').getBoundingClientRect().right + 1"
    )
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    proposal.select_option("2")
    item.get_by_role("button", name="Send Proposal").click()
    expect(item.get_by_role("button", name="Edit Proposal")).to_be_visible()
    page.get_by_role("button", name="Switch account").click()
    sign_in(page, "volunteer")
    page.get_by_role("button", name="Notifications (1)").click()
    expect(page.get_by_text("A different time is available.")).to_be_visible()
    expect(page.get_by_text("Original shift", exact=True)).to_be_visible()
    expect(page.get_by_text("Proposed shift", exact=True)).to_be_visible()
    page.get_by_role("button", name="My Requests").click()
    original = page.get_by_role("article").filter(
        has=page.get_by_role("heading", name="Request #5", exact=True)
    )
    original.get_by_role("button", name="View receipt for request #5").click()
    selected = page.get_by_role("region", name="Current status")
    proposal = page.get_by_role("region", name="Proposed alternate shift")
    expect(selected).to_contain_text("Pantry packing")
    expect(selected).to_contain_text("Harbor pantry")
    expect(proposal).to_contain_text("Garden crew")
    expect(proposal).to_contain_text("10:30 AM–12:30 PM Eastern time")
    expect(proposal).to_contain_text("Awaiting your response")
    page.get_by_role("button", name="Back to requests").click()
    original.get_by_role("button", name="That works for me", exact=True).click()
    expect(original.get_by_text("Withdrawn")).to_be_visible()
    replacement = page.get_by_role("article").filter(
        has=page.get_by_role("heading", name="Request #7", exact=True)
    )
    expect(replacement).to_contain_text("Garden crew")
    expect(replacement).to_contain_text("Waiting for approval")
    original.get_by_text("Status history", exact=True).click()
    expect(original.get_by_text("Accepted proposal · Garden crew")).to_be_visible()
    original.get_by_role("button", name="View receipt for request #5").click()
    steps = page.get_by_role("region", name="Status progression")
    expect(steps.locator('[aria-current="step"]')).to_have_text("Withdrawn · Current")
    expect(page.get_by_role("button", name="Download shift (.ics)")).to_have_count(0)
    expect(proposal).to_have_count(0)
    expect(selected).to_contain_text("No place is currently reserved.")
    expect(page.get_by_role("region", name="Status history")).to_contain_text(
        "Accepted proposal · Garden crew"
    )
    page.get_by_role("button", name="View replacement request #7").click()
    expect(steps.locator('[aria-current="step"]')).to_have_text(
        "Pending review · Current"
    )
    expect(page.get_by_role("button", name="Download shift (.ics)")).to_have_count(0)
    page.get_by_role("button", name="My Schedule").click()
    expect(page.get_by_role("region", name="Weekly schedule")).to_be_visible()
    expect(page.locator('dl[aria-label="Schedule summary"] dd')).to_have_text(
        ["0", "2", "0 h"]
    )
    expect(page.get_by_role("region", name="Next confirmed shift")).to_contain_text(
        "No upcoming confirmed shift"
    )
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def sign_in(page, account):
    page.get_by_role("button", name=f"Autofill demo {account}").click()
    page.get_by_role("button", name="Sign in", exact=True).click()


def request_slot(page, name, shift):
    page.get_by_label("Full name").fill(name)
    days = page.locator('input[name="day"]')
    for day in days.all():
        day.uncheck()
    (days.last if shift == "Supply sorting" else days.first).check()
    page.locator("#preferences-form").get_by_role(
        "checkbox", name=shift, exact=True
    ).check()
    page.locator("[data-recommendation-rows]").get_by_role(
        "checkbox", name=shift
    ).check()
    page.get_by_role("button", name="Request selected shifts").click()


def test_public_receipt_print(page, demo_url):
    page.goto(demo_url)
    sign_in(page, "volunteer")
    request_slot(page, "Osprey", "Pantry packing")
    print_button = page.get_by_role("button", name="Print / Save as PDF")
    page.evaluate(
        "window.print = () => document.body.setAttribute('data-printed', 'yes')"
    )
    print_button.press("Enter")
    expect(page.locator("body")).to_have_attribute("data-printed", "yes")

    page.emulate_media(media="print")
    expect(print_button).to_be_hidden()
    expect(page.get_by_role("button", name="Back to requests")).to_be_hidden()
    expect(page.get_by_role("navigation", name="Volunteer navigation")).to_be_hidden()
    expect(page.get_by_role("heading", name="Request #5", exact=True)).to_be_visible()
    status = page.get_by_role("region", name="Current status")
    for detail in (
        "Osprey",
        "Pantry packing",
        "Harbor pantry",
        "Eastern time",
        "No place is reserved",
    ):
        expect(status).to_contain_text(detail)
    expect(page.get_by_role("region", name="Status progression")).to_be_visible()
    expect(
        page.get_by_role("region", name="Status history").locator("time")
    ).to_be_visible()


@pytest.mark.parametrize("width", [390, 1280])
def test_demo_accounts_calendar_and_tracking(page, demo_url, width):
    page.set_viewport_size({"width": width, "height": 900})
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.goto(demo_url)
    page.get_by_role("button", name="Copy demo volunteer email").click()
    assert page.evaluate("navigator.clipboard.readText()") == "volunteer@harbor.example"
    page.get_by_role("button", name="Copy demo coordinator password").click()
    assert page.evaluate("navigator.clipboard.readText()") == "HarborCoordinator26!"
    page.get_by_role("button", name="Autofill demo volunteer").click()
    page.get_by_label("Password", exact=True).fill("incorrect")
    page.get_by_role("button", name="Sign in", exact=True).click()
    expect(page.get_by_role("alert")).to_contain_text("incorrect")

    page.get_by_text("Create a volunteer account", exact=True).click()
    page.get_by_label("Fictional name").fill("Sparrow")
    page.get_by_label("Fictional email").fill("sparrow@harbor.example")
    page.get_by_label("Fictional password").fill("Fictional123")
    page.get_by_role("button", name="Create volunteer account").click()
    expect(page.get_by_role("heading", name="Find a shift", exact=True)).to_be_visible()
    expect(page.get_by_label("Full name")).to_have_value("Sparrow")
    request_slot(page, "Sparrow", "Garden crew")
    expect(page.get_by_role("heading", name="Request #5", exact=True)).to_be_visible()

    page.get_by_role("button", name="Switch account").click()
    sign_in(page, "volunteer")
    page.get_by_role("button", name="My Requests").click()
    expect(page.get_by_text("You have no requests yet.")).to_be_visible()
    page.get_by_role("button", name="Find Shifts").click()
    request_slot(page, "Robin", "Supply sorting")
    expect(page.get_by_role("heading", name="Request #6", exact=True)).to_be_visible()

    page.get_by_role("button", name="Switch account").click()
    sign_in(page, "coordinator")
    calendar = page.get_by_role("region", name="Weekly schedule")
    finch = calendar.get_by_role("button").filter(has_text="Finch")
    puffin = calendar.get_by_role("button").filter(has_text="Puffin")
    expect(calendar.locator(".week-hours")).to_contain_text("8:00 AM")
    expect(calendar.locator("[data-window]").first).to_be_visible()
    left, right = finch.bounding_box(), puffin.bounding_box()
    assert left["y"] == right["y"] and left["x"] + left["width"] <= right["x"]
    assert finch.get_attribute("data-color") != puffin.get_attribute("data-color")
    page.get_by_role("listitem").filter(has_text="Sparrow").get_by_role(
        "button", name="Confirm"
    ).click()
    expect(calendar.get_by_role("button").filter(has_text="Sparrow")).to_contain_text(
        "Confirmed"
    )
    page.get_by_role("listitem").filter(has_text="Robin").get_by_role(
        "button", name="Decline"
    ).click()
    garden = (
        page.get_by_role("article")
        .filter(has_text="Garden crew")
        .filter(has_text="places open")
    )
    expect(garden).to_contain_text("1 / 2 places open")
    filters = page.get_by_role("navigation", name="Filter requests by status")
    filters.get_by_role("button", name="Declined").click()
    expect(page.get_by_role("listitem").filter(has_text="Robin")).to_be_visible()
    filters.get_by_role("button", name="Confirmed").click()
    expect(page.get_by_role("listitem").filter(has_text="Sparrow")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.get_by_role("button", name="Switch account").click()
    page.get_by_label("Email", exact=True).fill("sparrow@harbor.example")
    page.get_by_label("Password", exact=True).fill("Fictional123")
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.reload()
    page.get_by_role("button", name="My Requests").click()
    record = page.get_by_role("article").filter(has_text="Request #5")
    expect(record).to_contain_text("You're confirmed!")
    expect(record).to_contain_text("Decision date")
    expect(page.get_by_text("Robin", exact=True)).to_have_count(0)
    record.get_by_text("Status history", exact=True).click()
    expect(record.get_by_text("Pending review → Confirmed")).to_be_visible()
    record.get_by_role("button", name="View receipt for request #5").click()
    expect(page.get_by_role("heading", name="Status history")).to_be_visible()
    steps = page.get_by_role("region", name="Status progression")
    expect(steps.locator('[aria-current="step"]')).to_have_text("Confirmed · Current")
    expect(page.locator(".events time")).to_have_count(2)
    expect(page.get_by_role("region", name="Current status")).to_contain_text(
        "A place is reserved for you"
    )
    with page.expect_download() as individual_download:
        page.get_by_role("button", name="Download shift (.ics)").press("Enter")
    assert (
        individual_download.value.suggested_filename == "harbor-helpers-request-5.ics"
    )
    individual = individual_download.value.path().read_text(encoding="utf-8")
    uid = next(line for line in individual.splitlines() if line.startswith("UID:"))
    assert "SUMMARY:Garden crew" in individual
    assert "Sparrow" not in individual and "sparrow@harbor.example" not in individual

    page.get_by_role("button", name="My Schedule").press("Enter")
    schedule_counts = page.locator('dl[aria-label="Schedule summary"] dd')
    expect(schedule_counts).to_have_text(["1", "0", "2 h"])
    next_shift = page.get_by_role("region", name="Next confirmed shift")
    expect(next_shift).to_contain_text("Garden crew")
    expect(next_shift).to_contain_text("10:30 AM–12:30 PM Eastern time")
    expect(next_shift).to_contain_text("East pier garden")
    page.get_by_role("button", name="Next week").click()
    expect(schedule_counts).to_have_text(["1", "0", "2 h"])
    expect(
        page.get_by_text("Calendar downloads are snapshots.", exact=False)
    ).to_be_visible()
    with page.expect_download() as bulk_download:
        page.get_by_role(
            "button", name="Download upcoming confirmed shifts (.ics)"
        ).click()
    bulk = bulk_download.value.path().read_text(encoding="utf-8")
    assert bulk.count("BEGIN:VEVENT") == 1
    assert uid in bulk and "SUMMARY:Supply sorting" not in bulk
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.get_by_role("button", name="Switch account").click()
    sign_in(page, "volunteer")
    page.get_by_role("button", name="My Requests").click()
    expect(page.get_by_role("article").filter(has_text="Request #6")).to_contain_text(
        "Your request wasn’t approved"
    )
    page.get_by_role("button", name="My Schedule").click()
    expect(schedule_counts).to_have_text(["0", "0", "0 h"])
    expect(next_shift).to_contain_text("No upcoming confirmed shift")
    expect(
        page.get_by_role("button", name="Download upcoming confirmed shifts (.ics)")
    ).to_have_count(0)

    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Reset demo").click()
    sign_in(page, "volunteer")
    page.get_by_role("button", name="My Requests").click()
    expect(page.get_by_text("You have no requests yet.")).to_be_visible()


@pytest.mark.parametrize("width", [320, 1280])
def test_demo_receipt_progression_and_focus(page, demo_url, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(demo_url)
    sign_in(page, "volunteer")
    label = "W" * 40
    request_slot(page, label, "Pantry packing")

    receipt = page.get_by_role("heading", name="Request #5", exact=True)
    steps = page.get_by_role("region", name="Status progression")
    current = steps.locator('[aria-current="step"]')
    events = page.locator(".events time")
    expect(receipt).to_be_focused()
    expect(current).to_have_text("Pending review · Current")
    expect(steps.get_by_text("Decision · Next")).to_be_visible()
    expect(page.get_by_text("No place is reserved.", exact=False)).to_be_visible()
    expect(page.get_by_text(label, exact=True)).to_be_visible()
    expect(events).to_have_count(1)
    submitted_at = events.first.get_attribute("datetime")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    back = page.get_by_role("button", name="Back to requests")
    view = page.get_by_role("button", name="View receipt for request #5", exact=True)
    page.keyboard.press("Tab")
    expect(back).to_be_focused()
    expect(back).to_have_css("outline-style", "solid")
    page.keyboard.press("Enter")
    expect(view).to_be_focused()
    page.keyboard.press("Enter")
    expect(receipt).to_be_focused()

    switch = page.get_by_role("button", name="Switch account")
    switch.click()
    sign_in(page, "coordinator")
    queue = page.get_by_role("region", name="Request queue")
    for name in ("Finch", "Puffin"):
        queue.get_by_role("listitem").filter(has_text=name).get_by_role(
            "button", name="Confirm", exact=True
        ).click()
    full = queue.get_by_role("listitem").filter(has_text="REQUEST #5")
    expect(full).to_contain_text("Full · confirm unavailable")
    full.get_by_role("button", name="Decline", exact=True).click()

    other_tab = page.context.new_page()
    try:
        other_tab.goto(demo_url)
        expect(other_tab.get_by_role("heading", name="Sign in")).to_be_visible()
        sign_in(other_tab, "volunteer")
        other_tab.get_by_role("button", name="My Requests").click()
        other_tab.get_by_role("button", name="View receipt for request #5").click()
        declined = other_tab.get_by_role("region", name="Status progression")
        expect(declined.locator('[aria-current="step"]')).to_have_text(
            "Declined · Current"
        )
    finally:
        other_tab.close()

    switch.click()
    sign_in(page, "volunteer")
    page.reload()
    page.get_by_role("button", name="My Requests").click()
    view.click()
    expect(current).to_have_text("Declined · Current")
    expect(steps.get_by_text("Pending review · Complete")).to_be_visible()
    expect(events).to_have_count(2)
    expect(events.first).to_have_attribute("datetime", submitted_at)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("width", [320, 1280])
def test_my_requests_counts_search_and_keyboard(page, demo_url, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(demo_url)
    page.evaluate("""() => {
        const key = "harbor-helpers-demo-v3";
        const demo = JSON.parse(localStorage.getItem(key));
        const now = demo.createdAt;
        [[5,1,"pending",false], [51,2,"approved",false], [52,1,"rejected",false],
         [53,1,"rejected",true], [54,3,"approved",false]].forEach(
            ([id,shiftId,status,withdrawn]) => demo.requests.push({
                id, shiftId, status, withdrawn, label: "Test volunteer",
                owner: id === 54 ? "other@harbor.example" : "volunteer@harbor.example",
                history: [{ from: null, to: "pending", at: now },
                    ...(status === "pending" ? [] : [{ from: "pending", to: status, at: now }])]
            })
        );
        demo.nextId = 55;
        localStorage.setItem(key, JSON.stringify(demo));
    }""")
    page.reload()
    sign_in(page, "volunteer")
    page.get_by_role("button", name="My Requests").click()
    totals = page.locator(".request-totals dd")
    expect(totals).to_have_text(["4", "1", "1", "1", "1"])
    expect(page.get_by_role("heading", name="Request #54", exact=True)).to_have_count(0)

    search = page.get_by_role("searchbox", name="Search by request ID or activity")
    status = page.get_by_label("Request status", exact=True)
    search.fill("Request #5")
    expect(search).to_be_focused()
    expect(page.locator("#request-result-count")).to_have_text("1 request shown")
    view = page.get_by_role("button", name="View receipt for request #5", exact=True)
    view.press("Enter")
    expect(page.get_by_role("heading", name="Request #5", exact=True)).to_be_focused()
    page.get_by_role("button", name="Back to requests").press("Enter")
    expect(view).to_be_focused()
    expect(search).to_have_value("Request #5")
    search.fill("PaNtrY")
    expect(status).to_have_accessible_name("Request status")
    status.focus()
    status.select_option("withdrawn")
    expect(status).to_be_focused()
    expect(page.get_by_role("heading", name="Request #53", exact=True)).to_be_visible()
    expect(page.get_by_role("heading", name="Request #52", exact=True)).to_have_count(0)
    expect(totals).to_have_text(["4", "1", "1", "1", "1"])

    search.fill("Garden")
    expect(page.get_by_text("No requests match", exact=False)).to_be_visible()
    page.get_by_role("button", name="Clear filters").press("Enter")
    expect(search).to_be_focused()
    expect(status).to_have_value("all")
    expect(page.locator("#request-result-count")).to_have_text("4 requests shown")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
