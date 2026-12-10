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
    planner = page.get_by_role("heading", name="Availability", exact=True).locator("..")
    planner.locator('input[name="day"]').first.check()
    planner.locator('input[name="day"]').last.check()
    planner.locator('input[name="activity"][value="1"]').check()
    planner.locator('input[name="activity"][value="3"]').check()
    selected = page.locator('#batch-form input[name="shift"]:checked')
    expect(selected).to_have_count(2)
    expect(page.locator(".recommendation-summary")).to_have_text("2 selected · 4h")
    planner.locator('input[name="goal"]').fill("2")
    expect(selected).to_have_count(1)
    planner.locator('input[name="goal"]').fill("4")
    expect(selected).to_have_count(2)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_label("Name for these requests").fill("Sparrow")
    page.get_by_role("button", name="Submit selected requests").click()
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
    expect(page.get_by_text("Schedule change awaiting your response.")).to_be_visible()
    expect(page.get_by_text("Original shift", exact=True)).to_be_visible()
    expect(page.get_by_text("Proposed shift", exact=True)).to_be_visible()
    page.get_by_role("button", name="My Requests").click()
    original = page.get_by_role("article").filter(
        has=page.get_by_role("heading", name="Request #5", exact=True)
    )
    original.get_by_role("button", name="Accept", exact=True).click()
    expect(original.get_by_text("Withdrawn")).to_be_visible()
    replacement = page.get_by_role("article").filter(
        has=page.get_by_role("heading", name="Request #7", exact=True)
    )
    expect(replacement).to_contain_text("Garden crew")
    expect(replacement).to_contain_text("Pending review")
    original.get_by_text("Status history", exact=True).click()
    expect(original.get_by_text("Accepted proposal · Garden crew")).to_be_visible()
    page.get_by_role("button", name="My Schedule").click()
    expect(page.get_by_role("region", name="Weekly schedule")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def sign_in(page, account):
    page.get_by_role("button", name=f"Autofill demo {account}").click()
    page.get_by_role("button", name="Sign in", exact=True).click()


def request_slot(page, name, shift):
    page.get_by_label("Fictional volunteer label").fill(name)
    page.get_by_role("radio", name=shift).check()
    page.get_by_role("button", name="Submit request").click()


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
    expect(
        page.get_by_role("heading", name="Request a shift", exact=True)
    ).to_be_visible()
    expect(page.get_by_label("Fictional volunteer label")).to_have_value("Sparrow")
    request_slot(page, "Sparrow", "Garden crew")
    expect(page.get_by_role("heading", name="Request #5", exact=True)).to_be_visible()

    page.get_by_role("button", name="Switch account").click()
    sign_in(page, "volunteer")
    page.get_by_role("button", name="My Requests").click()
    expect(page.get_by_text("You have no requests yet.")).to_be_visible()
    page.get_by_role("button", name="Find Shifts").click()
    date_choice = page.get_by_label("Volunteer date")
    date_choice.select_option(index=1)
    expect(page.get_by_role("radio", name="Garden crew")).to_have_count(0)
    request_slot(page, "Robin", "Supply sorting")
    expect(page.get_by_role("heading", name="Request #6", exact=True)).to_be_visible()

    page.get_by_role("button", name="Switch account").click()
    sign_in(page, "coordinator")
    calendar = page.get_by_role("region", name="Weekly schedule")
    finch = calendar.get_by_role("button").filter(has_text="Finch")
    puffin = calendar.get_by_role("button").filter(has_text="Puffin")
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
    expect(record).to_contain_text("Confirmed")
    expect(record).to_contain_text("Decision date")
    expect(page.get_by_text("Robin", exact=True)).to_have_count(0)
    record.get_by_text("Status history", exact=True).click()
    expect(record.get_by_text("Pending review → Confirmed")).to_be_visible()
    record.get_by_role("button", name="View receipt for request #5").click()
    expect(page.get_by_role("heading", name="Status history")).to_be_visible()

    page.get_by_role("button", name="Switch account").click()
    sign_in(page, "volunteer")
    page.get_by_role("button", name="My Requests").click()
    expect(page.get_by_role("article").filter(has_text="Request #6")).to_contain_text(
        "Declined"
    )

    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Reset demo").click()
    sign_in(page, "volunteer")
    page.get_by_role("button", name="My Requests").click()
    expect(page.get_by_text("You have no requests yet.")).to_be_visible()
