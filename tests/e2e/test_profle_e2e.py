"""End-to-end tests of the profile page, run in a real browser."""
from uuid import uuid4

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.test_e2e import PASSWORD, log_in, register_user

pytestmark = pytest.mark.e2e

NEW_PASSWORD = "BrandNew456!"


@pytest.fixture
def app_url(fastapi_server: str) -> str:
    return fastapi_server.rstrip("/")


@pytest.fixture
def username(app_url: str) -> str:
    return register_user(app_url)


@pytest.fixture
def profile(page: Page, app_url: str, username: str) -> Page:
    """The profile page of a new user, reached from the dashboard's link."""
    log_in(page, app_url, username)
    page.wait_for_url("**/dashboard")
    page.click("#layoutProfileLink")
    page.wait_for_url("**/profile")
    expect(page.locator("#username")).to_have_value(username)
    return page


def change_password(page: Page, current: str, new: str, confirm: str) -> None:
    page.fill("#current_password", current)
    page.fill("#new_password", new)
    page.fill("#confirm_new_password", confirm)
    page.click('#passwordForm button[type="submit"]')


# ---------------------------------------------------------------------------
# Positive scenarios
# ---------------------------------------------------------------------------
def test_change_password_and_log_in_again(profile: Page, app_url: str, username: str):
    """The whole flow: log in, open profile, change password, log in again."""
    change_password(profile, PASSWORD, NEW_PASSWORD, NEW_PASSWORD)
    expect(profile.locator("#successMessage")).to_contain_text("Password changed")
    profile.wait_for_url("**/login")

    # The old password no longer works
    log_in(profile, app_url, username, PASSWORD)
    expect(profile.locator("#errorMessage")).to_have_text("Invalid username or password")

    log_in(profile, app_url, username, NEW_PASSWORD)
    profile.wait_for_url("**/dashboard")


def test_update_profile(profile: Page, app_url: str):
    new_name = f"new_{uuid4().hex[:12]}"
    profile.fill("#username", new_name)
    profile.fill("#email", f"{new_name}@example.com")
    profile.fill("#first_name", "Ada")
    profile.click('#profileForm button[type="submit"]')
    expect(profile.locator("#successMessage")).to_have_text("Profile updated.")
    expect(profile.locator("#layoutUserWelcome")).to_have_text(f"Welcome, {new_name}!")

    # The changes are still there after a reload
    profile.reload()
    expect(profile.locator("#username")).to_have_value(new_name)
    expect(profile.locator("#email")).to_have_value(f"{new_name}@example.com")
    expect(profile.locator("#first_name")).to_have_value("Ada")


# ---------------------------------------------------------------------------
# Negative scenarios
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "field, value, message",
    [
        ("username", "ab", "Username must be between 3 and 50 characters."),
        ("email", "not-an-email", "Please enter a valid email address."),
        ("last_name", "   ", "Please enter your first and last name."),
    ],
)
def test_update_profile_rejects_invalid_values(
    profile: Page, field: str, value: str, message: str
):
    profile.fill(f"#{field}", value)
    profile.click('#profileForm button[type="submit"]')
    expect(profile.locator("#errorMessage")).to_have_text(message)


def test_update_profile_rejects_taken_username(profile: Page, app_url: str, username: str):
    profile.fill("#username", register_user(app_url))
    profile.click('#profileForm button[type="submit"]')
    expect(profile.locator("#errorMessage")).to_have_text("Username or email already exists")
    profile.reload()
    expect(profile.locator("#username")).to_have_value(username)


@pytest.mark.parametrize(
    "current, new, confirm, message",
    [
        ("", NEW_PASSWORD, NEW_PASSWORD, "Please enter your current password."),
        (PASSWORD, "Short1!", "Short1!", "at least 8 characters"),
        (PASSWORD, "alllowercase1!", "alllowercase1!", "an uppercase letter"),
        (PASSWORD, "NoSpecialChar1", "NoSpecialChar1", "a special character"),
        (PASSWORD, NEW_PASSWORD, "Different123!", "New passwords do not match."),
        (PASSWORD, PASSWORD, PASSWORD, "must be different"),
        # Passes the checks in the browser, but the API rejects it
        ("WrongPass123!", NEW_PASSWORD, NEW_PASSWORD, "Current password is incorrect"),
    ],
)
def test_change_password_rejects_invalid_values(
    profile: Page, current: str, new: str, confirm: str, message: str
):
    change_password(profile, current, new, confirm)
    expect(profile.locator("#errorMessage")).to_contain_text(message)


def test_profile_requires_login(page: Page, app_url: str):
    page.goto(f"{app_url}/profile")
    page.wait_for_url("**/login")


def test_profile_link_is_hidden_when_logged_out(page: Page, app_url: str):
    page.goto(f"{app_url}/login")
    expect(page.locator("#layoutProfileLink")).to_be_hidden()