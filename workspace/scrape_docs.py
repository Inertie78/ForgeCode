import requests
from bs4 import BeautifulSoup
def scrape(url):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    return soup.prettify()
if __name__ == '__main__':
    content = scrape('https://docs.python.org/3/')
    with open('python_docs.html', 'w') as f:
        f.write(content)