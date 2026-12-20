"""Run the local publishing checks with Python 3.9+ and Node.js."""
import json
import re
import subprocess
import sys
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

from bump_version import current_version
from sync_catalog import ORIGIN, canonical, catalog
from sync_partials import SITE, html_files, load_partials, sync_file

VOID = set('area base br col embed hr img input link meta param source track wbr'.split())


def require(condition, message):
    if not condition:
        sys.exit(message)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.route = '/' + path.relative_to(SITE).as_posix()
        self.source = path.read_text(encoding='utf-8')
        self.stack = []
        self.ids = set()
        self.references = []
        self.metadata = {}
        self.has_feed = False
        self.feed_html()

    def feed_html(self):
        super().feed(self.source)
        self.close()
        require(not self.stack, f'{self.route} unclosed tags {self.stack}')

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag not in VOID:
            self.stack.append(tag)
        if 'id' in attributes:
            key = attributes['id']
            require(key not in self.ids, f'{self.route} duplicate id {key}')
            self.ids.add(key)
        for key in ('href', 'src'):
            if key in attributes:
                self.references.append(attributes[key])
        if tag == 'meta':
            self.metadata[attributes.get('name') or attributes.get('property')] = attributes.get('content')
        if tag == 'link' and attributes.get('rel') == 'canonical':
            self.metadata['canonical'] = attributes['href']
        if tag == 'link' and attributes.get('href') == '/feed.xml':
            self.has_feed = True

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        require(self.stack and self.stack.pop() == tag,
                f'{self.route} line {self.getpos()[0]} unexpected </{tag}>')


def check():
    pages = {page.route: page for page in map(Page, html_files())}
    bios = {url: unescape(re.search('<h1>([^<]+)</h1>', page.source)[1])
            for url, page in pages.items() if url.startswith('/posts/')}
    version = current_version()
    partials = load_partials()
    worker = (SITE / 'sw.js').read_text()
    assets = set(re.findall(r"'(/[^']*)'", worker.split('];', 1)[0]))
    for url in assets:
        require(url == '/' or (SITE / urlsplit(url).path[1:]).is_file(), f'Missing cache asset {url}')
    for url, page in pages.items():
        synced, _ = sync_file(SITE / url[1:], partials)
        require(synced == page.source, f'{url} run python3 scripts/sync_partials.py')
        require(page.has_feed and page.source.count('<h1>') == 1, f'{url} check heading and feed')
        if url != '/404.html':
            for key in ('canonical', 'og:url'):
                require(page.metadata.get(key) == canonical(url), f'{url} incorrect {key}')
        for reference in page.references:
            link = urlsplit(urljoin(ORIGIN + url, reference))
            if link.hostname != 'burslem.org':
                continue
            route = link.path or '/'
            if route == '/':
                route = '/index.html'
            elif route + '.html' in pages:
                route += '.html'
            target = (SITE / route[1:]).resolve()
            require(target.is_relative_to(SITE) and target.is_file(), f'{url} missing {reference}')
            if route.startswith('/assets/'):
                require(link.query == f'v={version}' and reference in assets,
                        f'{url} incorrect asset version or cache entry for {reference}')
            if link.fragment and route in pages:
                require(link.fragment in pages[route].ids, f'{url} missing anchor {reference}')
        scripts = re.findall(r'<script type="application/ld\+json"([^>]*)>(.*?)</script>', page.source, re.S)
        data = [json.loads(script) for _, script in scripts]
        authored = [item for (attributes, _), item in zip(scripts, data) if 'data-catalog' not in attributes]
        require(len(scripts) - len(authored) <= 1, f'{url} has more than one generated JSON-LD block')
        if url in bios:
            require(len(authored) == 1 and authored[0].get('@type') == 'Person', f'{url} missing Person')
            person = authored[0]
            require(person.get('@id') == canonical(url) + '#person', f'{url} Person @id must match the canonical URL')
            require(person['name'] == bios[url] and person['url'] == canonical(url),
                    f'{url} wrong Person name or URL')
            for key in ('description', 'og:description', 'twitter:description'):
                require(page.metadata.get(key) == person['description'], f'{url} inconsistent {key}')
            years = re.search(r'<p class="metadata">([^<]+)</p>', page.source)[1]
            for field in ('birthDate', 'deathDate'):
                if field in person:
                    year = person[field][:4]
                    require(re.fullmatch(r'\d{4}', year) and year in years, f'{url} check {field}')

    home = pages['/index.html'].source
    chips = set(re.findall(r'<button class="timeline-chip[^"]*" data-century="([^"]+)"', home))
    for kind, pattern in [('menu', r'<a class="menu-child"[^>]*href="([^"]+)">([^<]+)</a>'),
                          ('cards', r'<a class="post-card"[^>]*href="([^"]+)"><h2>([^<]+)</h2>')]:
        entries = re.findall(pattern, home)
        require(len(entries) == len(bios) and {url: unescape(name) for url, name in entries} == bios,
                f'{kind} must link each person once with the correct name')
    require(chips == {'all', *re.findall(r'class="post-card" data-century="([^"]+)"', home)},
            'Check century filters against cards')
    redirects = set()
    for line in (SITE / '_redirects').read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            old, destination, status = line.split()
            require(old not in redirects and destination.removesuffix('.html') + '.html' in pages
                    and status == '301', f'Invalid redirect {line}')
            redirects.add(old)
    for path, content in catalog().items():
        require(path.read_text(encoding='utf-8') == content, f'{path.name} run python3 scripts/sync_catalog.py')
    ET.parse(SITE / 'sitemap.xml')
    guids = ET.parse(SITE / 'feed.xml').findall('./channel/item/guid')
    require(len({guid.text for guid in guids}) == len(bios), 'Check feed item identifiers')
    for script in [SITE / 'sw.js', *sorted((SITE / 'assets').glob('*.js'))]:
        subprocess.run(['node', '--check', script], check=True)
    print(f'Passed {len(pages)} pages, {len(bios)} biographies, {len(redirects)} redirects, '
          f'catalog, local links, shared HTML, metadata, JS syntax and cache v{version}.')


if __name__ == '__main__':
    check()
