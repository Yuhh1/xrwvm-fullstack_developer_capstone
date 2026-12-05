"""Capture real browser evidence from the locally running capstone app."""
import os
from pathlib import Path
from PIL import ImageGrab
from playwright.sync_api import sync_playwright, expect

BASE = os.getenv("BASE", "http://127.0.0.1:8000")
PASSWORD = os.environ["DEMO_PASSWORD"]
USER = os.getenv("DEMO_USER", "root")
OUT = Path("evidence")
OUT.mkdir(exist_ok=True)

def capture(page, name):
    page.wait_for_timeout(900)
    # Capture the entire Xvfb desktop, including the browser URL bar.
    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(OUT / (name + ".png"))

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=False, args=["--start-maximized", "--no-sandbox", "--disable-dev-shm-usage"])
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    page.goto(BASE + "/admin/")
    page.locator("#id_username").fill(USER)
    page.locator("#id_password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_text("Site administration", exact=True)).to_be_visible()
    capture(page, "admin_login")
    page.get_by_role("button", name="Log out").click()
    expect(page.get_by_role("link", name="Log in again")).to_be_visible()
    capture(page, "admin_logout")
    page.goto(BASE + "/dealers")
    expect(page.locator("tbody tr").first).to_be_visible(timeout=30000)
    capture(page, "get_dealers")
    page.goto(BASE + "/login")
    page.get_by_label("Username").fill(USER)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Login", exact=True).click()
    expect(page.get_by_role("link", name="Review Dealer").first).to_be_visible(timeout=30000)
    capture(page, "get_dealers_loggedin")
    page.locator("select").select_option("Kansas")
    expect(page).to_have_url(BASE + "/dealers/Kansas")
    expect(page.locator("tbody tr").first).to_be_visible()
    expect(page.locator("tbody tr td:nth-child(5)").first).to_have_text("Kansas")
    capture(page, "dealersbystate")
    page.goto(BASE + "/dealer/15")
    expect(page.locator("article.card").first).to_be_visible(timeout=30000)
    capture(page, "dealer_id_reviews")
    page.get_by_role("link", name="Review Dealer").click()
    page.get_by_label("Review", exact=True).fill("Fantastic services. Friendly staff and a smooth purchase experience.")
    page.get_by_label("Car make and model").select_option(index=1)
    capture(page, "dealership_review_submission")
    page.get_by_role("button", name="Submit Review").click()
    expect(page).to_have_url(BASE + "/dealer/15", timeout=30000)
    page.reload(wait_until="networkidle")
    review = page.locator("article.card").filter(has_text="Fantastic services. Friendly staff and a smooth purchase experience.").last
    expect(review).to_be_visible(timeout=30000)
    review.evaluate("(el) => el.scrollIntoView({block: 'center', behavior: 'instant'})")
    capture(page, "added_review")
    browser.close()
