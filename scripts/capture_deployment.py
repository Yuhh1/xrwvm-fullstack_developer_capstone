"""Exercise a live capstone deployment and capture the actual browser address bar."""
import os
import secrets
import time
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from capture_browser import capture


def public_origin(name):
    url = os.environ[name].rstrip("/")
    origin = urlsplit(url)
    if origin.scheme != "https" or not origin.hostname or origin.path or origin.query or origin.fragment:
        raise ValueError(f"{name} must contain the HTTPS origin of the deployed service")
    return url


def capture_deployment(page):
    base = public_origin("DEPLOYED_WEB")
    sentiment = public_origin("DEPLOYED_SENTIMENT")
    response = page.goto(sentiment + "/analyze/Fantastic")
    assert response.ok and response.json()["sentiment"] == "positive"
    capture("sentiment_analyzer")
    page.goto(base + "/")
    expect(page.get_by_role("heading", name="Welcome to Best Cars Dealership")).to_be_visible()
    capture("deployed_landingpage")

    # Use a customer account distinct from the administrator of the lab.
    username = "huy-" + str(int(time.time()))
    page.get_by_role("link", name="Register", exact=True).click()
    for label, value in [
        ("Username", username), ("First Name", "Hoang"), ("Last Name", "Huy"),
        ("Email", username + "@example.com"), ("Password", secrets.token_urlsafe(24)),
    ]:
        page.get_by_label(label, exact=True).fill(value)
    page.get_by_role("button", name="Register").click()
    expect(page.get_by_role("link", name="Post Review").first).to_be_visible()
    page.get_by_role("link", name="Best Cars Dealership").click()
    expect(page.locator("nav")).to_contain_text(username)
    capture("deployed_loggedin")

    page.goto(base + "/dealer/15")
    expect(page.locator("article.card").first).to_be_visible()
    expect(page.get_by_role("heading", name="Tempsoft Car Dealership")).to_be_visible()
    capture("deployed_dealer_detail")
    page.get_by_role("link", name="Review Dealer").click()
    review_text = "The team at Tempsoft explained the Toyota Camry features clearly and made pickup easy."
    page.get_by_label("Review", exact=True).fill(review_text)
    page.get_by_label("Car make and model").select_option(label="Toyota Camry")
    page.get_by_role("button", name="Submit Review").click()
    expect(page).to_have_url(base + "/dealer/15", timeout=90000)
    page.reload()
    card = page.locator("article.card").filter(has_text=review_text).filter(has_text="Hoang Huy").last
    expect(card).to_contain_text("Toyota Camry")
    card.evaluate("(el) => el.scrollIntoView({block:'center',behavior:'instant'})")
    capture("deployed_add_review")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False, args=["--window-size=1440,1000", "--window-position=0,0",
                                                            "--disable-dev-shm-usage"])
        page = browser.new_context(no_viewport=True).new_page()
        page.set_default_timeout(90000)
        capture_deployment(page)
        if os.environ.get("CI_RUN_URL"):
            page.goto(os.environ["CI_RUN_URL"], wait_until="domcontentloaded")
            expect(page.get_by_text("Success", exact=True).first).to_be_visible(timeout=60000)
            capture("CICD")
        browser.close()
