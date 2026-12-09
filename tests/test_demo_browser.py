from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import expect


@pytest.fixture(scope="module")
def demo_url():
    docs = Path(__file__).resolve().parents[1] / "docs"
    handler = partial(SimpleHTTPRequestHandler, directory=str(docs))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize("width", [320, 1280])
def test_demo_receipt_progression_and_focus(page, demo_url, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.clock.install()
    page.goto(demo_url)
    customer = page.get_by_role("button", name="Enter customer view")
    customer.click()
    label = "W" * 40
    page.get_by_label("Pantry packing").check()
    page.get_by_label("Fictional volunteer label").fill(label)
    page.get_by_role("button", name="Submit request").click()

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
    view = page.get_by_role("button", name="View status", exact=True)
    page.keyboard.press("Tab")
    expect(back).to_be_focused()
    expect(back).to_have_css("outline-style", "solid")
    page.keyboard.press("Enter")
    expect(view).to_be_focused()
    page.keyboard.press("Enter")
    expect(receipt).to_be_focused()
    back.click()
    page.get_by_label("Garden crew").check()
    page.get_by_label("Fictional volunteer label").fill(label)
    expect(page.get_by_text("Schedule overlap:", exact=False)).to_be_visible()
    page.get_by_role("button", name="Submit request").click()

    switch = page.get_by_role("button", name="Switch role")
    switch.click()
    page.get_by_role("button", name="Enter admin view").click()
    metrics = page.get_by_role("region", name="Coordinator metrics")
    expect(metrics).to_contain_text("Total open spots")
    page.get_by_label("Sort by").select_option("demand")
    queue = page.locator(".queue-list")
    for name in ("Finch", "Puffin"):
        queue.get_by_role("listitem").filter(has_text=name).get_by_role(
            "button", name="Confirm", exact=True
        ).click()
    full = queue.get_by_role("listitem").filter(has_text="Request #5")
    expect(full).to_contain_text("Full · confirm unavailable")
    full.get_by_role("button", name="Decline", exact=True).click()
    queue.get_by_role("listitem").filter(has_text="Request #6").get_by_role(
        "button", name="Confirm", exact=True
    ).click()
    switch.click()
    customer.click()

    for request_id, outcome, meaning in [
        (5, "Declined", "this request is closed"),
        (6, "Confirmed", "You have a place on this shift"),
    ]:
        page.get_by_role("listitem").filter(
            has_text=f"Request #{request_id}"
        ).get_by_role("button", name="View status").click()
        expect(current).to_have_text(f"{outcome} · Current")
        expect(steps.get_by_text("Pending review · Complete")).to_be_visible()
        expect(page.get_by_text(meaning, exact=False)).to_be_visible()
        expect(events).to_have_count(2)
        if request_id == 5:
            expect(events.first).to_have_attribute("datetime", submitted_at)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        back.click()

    page.reload()
    customer.click()
    expect(view).to_have_count(2)
    page.get_by_role("listitem").filter(has_text="Request #5").get_by_role(
        "button", name="View status"
    ).click()
    expect(current).to_have_text("Declined · Current")
    expect(events.first).to_have_attribute("datetime", submitted_at)
    back.click()
    separate_tab = page.context.new_page()
    separate_tab.goto(demo_url)
    separate_tab.get_by_role("button", name="Enter customer view").click()
    expect(separate_tab.get_by_role("button", name="View status")).to_have_count(0)
    separate_tab.close()
    expect(view).to_have_count(2)

    page.clock.fast_forward(30 * 60 * 1000 + 1000)
    view.first.click()
    customer.click()
    expect(view).to_have_count(0)
    page.get_by_label("Supply sorting").check()
    page.get_by_label("Fictional volunteer label").fill("Sparrow")
    page.get_by_role("button", name="Submit request").click()
    page.get_by_role("button", name="Start fresh").click()
    customer.click()
    expect(view).to_have_count(0)
