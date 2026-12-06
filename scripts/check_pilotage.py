"""Warn maintainers of guide drift without changing the reviewed rate card."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

PAGE = Path(__file__).resolve().parents[1] / 'web/cruise-ship-pilotage-fees/index.html'
DIGEST = 'ad3ce01fddd9c02fcb6e8743651e24fe1cf46f0906e13641a652bd884175958d'


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and 'href' in a:
            self.links.append((a.get('id'), a['href']))


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "CoolCode-PortWindow/1.0 (+https://coolcode.ca/portwindow/)"}), timeout=20) as response:
        return response.read(10_000_000)


def check(download=fetch):
    links = dict(Links(PAGE.read_text(encoding='utf8')).links)
    index, edition = links['guide'], links['edition']
    guides = [urljoin(index, href) for _, href in Links(download(index).decode()).links
              if 'customer-guide' in href.lower() and href.lower().endswith('.pdf')]
    if not guides or guides[0] != edition:
        raise ValueError('First listed pilotage guide differs or is unavailable')
    if sha256(download(edition)).hexdigest() != DIGEST:
        raise ValueError('Pilotage guide contents differ')
    print('Listed guide and document match the reviewed edition.')


if __name__ == '__main__':
    check()
