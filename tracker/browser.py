"""Load pages with Selenium."""
import os

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

PRICE = (By.CSS_SELECTOR, '[data-test="instrument-price-last"]')


def create_driver() -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    headless = os.getenv("HEADLESS", "0") == "1"
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,1000")
    options.add_argument("--lang=en-US")
    options.add_argument("--no-sandbox")  # needed when Chrome runs as root in a container
    options.add_argument("--disable-dev-shm-usage")
    # Do not tell the site that the browser is controlled by a program
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    # "eager": do not wait for ads and images, only for the HTML itself
    options.page_load_strategy = "eager"
    driver = webdriver.Chrome(options=options)
    if headless:
        # Headless Chrome calls itself "HeadlessChrome", and sites block it
        agent = driver.execute_script("return navigator.userAgent")
        driver.execute_cdp_cmd("Network.setUserAgentOverride", {"userAgent": agent.replace("HeadlessChrome", "Chrome")})
    driver.set_page_load_timeout(60)
    return driver


def load_page(driver: webdriver.Chrome, url: str, timeout: int = 30) -> str:
    """Open the URL, wait until the price is there and return the HTML."""
    driver.get(url)
    try:
        WebDriverWait(driver, timeout).until(EC.presence_of_element_located(PRICE))
    except TimeoutException:
        raise TimeoutError(f"no price after {timeout}s, page title: {driver.title!r}") from None
    return driver.page_source
