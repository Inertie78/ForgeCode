#!/usr/bin/env python
import requests
from bs4 import BeautifulSoup
def scrape(url):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    return soup.prettify()
if __name__ == '__main__':
    url = 'https://docs.python.org/3/'
    content = scrape(url)
    with open('scraped_content.html', 'w') as f:
        f.write(content)