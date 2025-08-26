# src/extractor.py
from time import sleep
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup

def fetch_using_selenium(url):
    chromedriver_path = "/usr/bin/chromedriver"
    options = Options()
    options.BinaryLocation = "/usr/bin/chromium"
    service = Service(executable_path=chromedriver_path)
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.141 Safari/537.36")
    driver = webdriver.Chrome(service=service, options=options)
    driver.get(url)
    soup = BeautifulSoup(driver.page_source, 'html.parser')
    driver.quit()
    return soup

def fetch_raw_page(url, *args, **kwargs):
    """
    Fetch a raw page using Selenium, passing any additional arguments to fetch_using_selenium.
    Args:
        url (str): The URL to fetch.
        *args: Positional arguments for fetch_using_selenium.
        **kwargs: Keyword arguments for fetch_using_selenium.
    Returns:
        BeautifulSoup: Parsed HTML of the page.
    """
    soup = fetch_using_selenium(url, *args, **kwargs)
    return soup

if __name__ == "__main__":
    pass
