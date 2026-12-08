"""Capture the real desktop and browser chrome while exercising the capstone."""
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

from PIL import ImageGrab
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8000").rstrip("/")
BACKEND = os.environ.get("backend_url", "http://127.0.0.1:3030").rstrip("/")
USER = os.environ.get("DEMO_USER", "root")
OUT = Path("evidence")
OUT.mkdir(exist_ok=True)


def capture(name):
    time.sleep(0.6)
    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(OUT / (name + ".png"))


def capture_server():
    # Use a second real development server so its startup is visible in the terminal.
    cmd = ["xterm", "-title", "Django development server", "-fa", "Monospace",
           "-fs", "16", "-geometry", "100x24+20+30", "-e", sys.executable, "-u",
           "manage.py", "runserver", "127.0.0.1:8001", "--noreload"]
    with subprocess.Popen(cmd, cwd="server") as terminal:
        try:
            for attempt in range(30):
                if terminal.poll() is not None:
                    raise RuntimeError("Server terminal closed during startup")
                try:
                    with urlopen("http://127.0.0.1:8001/about", timeout=2):
                        break
                except OSError:
                    time.sleep(0.5)
            else:
                raise RuntimeError("The server in the terminal did not start")
            capture("django_server")
        finally:
            terminal.terminate()


def capture_json(page, path, name, check):
    response = page.goto(BACKEND + path)
    assert response.ok and check(response.json()), path
    capture(name)


def static_pages(page):
    for path, title, name in [("/about", "About Us", "about_us"), ("/contact", "Contact Us", "contact_us")]:
        page.goto(BASE + path)
        expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
        capture(name)


def express_endpoints(page):
    capture_json(page, "/fetchReviews/dealer/15", "dealer_review",
                 lambda rows: rows and all(row["dealership"] == 15 for row in rows))
    capture_json(page, "/fetchDealers", "dealerships", lambda rows: len(rows) > 1)
    capture_json(page, "/fetchDealer/15", "dealer_details", lambda row: row["id"] == 15)
    capture_json(page, "/fetchDealers/Kansas", "kansasDealers",
                 lambda rows: rows and all(row["state"] == "Kansas" for row in rows))

def admin_pages(page):
    page.goto(BASE + "/admin/")
    page.locator("#id_username").fill(USER)
    page.locator("#id_password").fill(os.environ["DEMO_PASSWORD"])
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_text("Site administration", exact=True)).to_be_visible()
    capture("admin_login")
    for model, name, entry in [("carmake", "cars", "Toyota"), ("carmodel", "car_models", "Camry")]:
        page.goto(f"{BASE}/admin/djangoapp/{model}/")
        expect(page.locator("#result_list").get_by_text(entry, exact=True).first).to_be_visible()
        capture(name)
    page.get_by_role("button", name="Log out").click()
    expect(page.get_by_role("link", name="Log in again")).to_be_visible()
    capture("admin_logout")


def login(page):
    page.goto(BASE + "/login")
    page.get_by_label("Username").fill(USER)
    page.get_by_label("Password").fill(os.environ["DEMO_PASSWORD"])
    page.get_by_role("button", name="Login", exact=True).click()
    expect(page.get_by_role("link", name="Post Review").first).to_be_visible()


def user_pages(page):
    page.goto(BASE + "/register")
    expect(page.get_by_role("heading", name="Sign-up")).to_be_visible()
    capture("sign-up")
    login(page)
    page.get_by_role("link", name="Best Cars Dealership").click()
    expect(page.get_by_role("heading", name="Welcome to Best Cars Dealership")).to_be_visible()
    expect(page.locator("nav")).to_contain_text(USER)
    capture("login")
    page.goto(BASE + "/")
    def logout_alert(dialog):
        assert USER in dialog.message, dialog.message
        capture("logout")
        dialog.accept()
    page.once("dialog", logout_alert)
    page.get_by_role("button", name="Logout").click()
    expect(page.get_by_role("link", name="Login", exact=True)).to_be_visible()


def dynamic_pages(page):
    page.goto(BASE + "/dealers")
    expect(page.locator("tbody tr").first).to_be_visible()
    capture("get_dealers")

    login(page)
    capture("get_dealers_loggedin")
    page.locator("select").select_option("Kansas")
    expect(page).to_have_url(BASE + "/dealers/Kansas")
    expect(page.locator("tbody tr td:nth-child(5)").first).to_have_text("Kansas")
    capture("dealersbystate")
    page.goto(BASE + "/dealer/15")
    expect(page.locator("article.card").first).to_be_visible()
    capture("dealer_id_reviews")
    page.get_by_role("link", name="Review Dealer").click()
    text = "Fantastic services. Friendly staff and a smooth purchase experience."
    page.get_by_label("Review", exact=True).fill(text)
    page.get_by_label("Car make and model").select_option(label="Toyota Camry")
    capture("dealership_review_submission")
    page.get_by_role("button", name="Submit Review").click()
    expect(page).to_have_url(BASE + "/dealer/15", timeout=30000)
    page.reload(wait_until="networkidle")
    review = page.locator("article.card").filter(has_text=text).last
    expect(review).to_contain_text("Toyota Camry")
    review.evaluate("(el) => el.scrollIntoView({block:'center',behavior:'instant'})")
    capture("added_review")


if __name__ == "__main__":
    groups = {"static": static_pages, "users": user_pages, "api": express_endpoints,
              "admin": admin_pages, "dynamic": dynamic_pages}
    selected = os.getenv("CAPTURE_GROUPS", ",".join(groups)).split(",")
    if "static" in selected:
        capture_server()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False, args=["--window-size=1440,1000",
                                     "--window-position=0,0", "--disable-dev-shm-usage"])
        for name in selected:
            context = browser.new_context(no_viewport=True)
            page = context.new_page()
            page.set_default_timeout(60000)
            groups[name](page)
            context.close()
        browser.close()
