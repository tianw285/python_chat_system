'''
1. Click Tools → Manage packages...
2. Search for requests and click Install.
3. Search for beautifulsoup4 and click Install.
'''
import requests
from bs4 import BeautifulSoup

url = "https://www.google.com/search?q=meaning+of+life"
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
