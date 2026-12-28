'''
1. Click Tools → Manage packages...
2. Search for requests and click Install.
3. Search for beautifulsoup4 and click Install.
'''
import requests
from bs4 import BeautifulSoup

url = "https://www.google.com/search?q=meaning+of+life"
search = input('Enter search here: ')
if search != '':
    words = search.split(' ')
    url_query = words[0]
    for i in range(1, len(words)-1):
        url_query += '+' + words[i]
    url = "https://www.google.com/search?q="+url_query

response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
response.raise_for_status()  # Raises an error if the request failed (404, 500, etc.)

soup = BeautifulSoup(response.text, "html.parser")

# Get the page title
print("Title:", soup.title.text)

# Get all paragraphs
for p in soup.find_all("p"):
    print(p.get_text(strip=True))

# Get all links
for a in soup.find_all("a", href=True):
    print(a.get_text(strip=True), "->", a["href"])
