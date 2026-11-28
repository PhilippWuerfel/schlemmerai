import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.django_db(transaction=True)


def test_shell_shows_sidebar_on_desktop(page: Page, live_server, csp_violations):
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(live_server.url)

    sidebar = page.locator("aside")
    expect(sidebar).to_be_visible()
    expect(sidebar.locator('[data-nav="cook"]')).to_have_attribute("aria-current", "page")
    expect(page.locator("nav.dock")).to_be_hidden()
    expect(page.get_by_role("heading", level=1)).to_be_visible()
    assert page.evaluate("typeof window.htmx") == "object"
    assert csp_violations == []


def test_shell_shows_tab_bar_on_phone(page: Page, live_server, csp_violations):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(live_server.url)

    dock = page.locator("nav.dock")
    expect(dock).to_be_visible()
    expect(dock.locator('[data-nav="cook"]')).to_have_class("dock-active")
    expect(page.locator("aside")).to_be_hidden()
    assert csp_violations == []


def test_admin_login_loads(page: Page, live_server, csp_violations):
    page.goto(f"{live_server.url}/admin/login/")
    expect(page.locator("#id_username")).to_be_visible()
    assert csp_violations == []
