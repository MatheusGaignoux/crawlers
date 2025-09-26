# src/extractor.py
import sys
import requests
from time import sleep
import json
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup

sys.path.append("..")

from src.config import BASE_DIR

def scroll_and_find(driver, max_iterations=200):
    iteration_count = 0
    
    while iteration_count < max_iterations:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        sleep(5)

        soup = BeautifulSoup(driver.page_source, 'html.parser')

        message_div = soup.find("div", class_="fl fl_cen")
        if message_div:
            print("Found the target div")
            break
        else:
            print(f"Target div not found, scrolling again... ({iteration_count + 1}/{max_iterations})")
        
        iteration_count += 1

    if iteration_count >= max_iterations:
        print("Reached maximum iterations without finding the target div.")
        
    return soup

def fetch_using_selenium_with_actions(url, max_iterations=200):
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
    
    try:
        WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.ID, "tc_privacy_button"))
        )
        privacy_button = driver.find_element(By.ID, "tc_privacy_button")
        privacy_button.click()
        print("Privacy button clicked.")
    except Exception as e:
        print("Error in finding privacy button:", e)
    
    try:
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.CLASS_NAME, "fl fl_cen"))
        )
        print("Target element found, the page has loaded.")
    except Exception as e:
        print("Error in finding the target element:", e)

    soup = scroll_and_find(driver, max_iterations)
    
    driver.quit()
    return soup

def fetch_using_selenium(url):
    sleep(5)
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

def fetch_using_zenrows(url, county="jp"):
    apikey = open(f"{BASE_DIR}/config/zenrows", "r", encoding="utf-8").read()
    params = {
        "url": url,
        "apikey": apikey,
        "premium_proxy": "true",
        "proxy_country": county,
    }
    response = requests.get("https://api.zenrows.com/v1/", params=params)
    return BeautifulSoup(response.text, "html.parser")

def fetch_using_requests_html(url):
    content = requests.get(url).text
    return BeautifulSoup(content, "html.parser")

def fetch_using_requests(url):
    response = requests.get(url)
    return json.loads(response.text)

def fetch_raw_page(url, method="selenium", *args, **kwargs):
    """
    Fetch a raw page using Selenium, passing any additional arguments to fetch_using_selenium.
    Args:
        url (str): The URL to fetch.
        *args: Positional arguments for fetch_using_selenium.
        **kwargs: Keyword arguments for fetch_using_selenium.
    Returns:
        BeautifulSoup: Parsed HTML of the page.
    """
    choices = {
        "selenium": fetch_using_selenium,
        "selenium_actions": fetch_using_selenium_with_actions,
        "zenrows": fetch_using_zenrows,
        "requests": fetch_using_requests,
        "requests_html": fetch_using_requests_html,
    }
    soup = choices[method](url)
    return soup

if __name__ == "__main__":
    pass
