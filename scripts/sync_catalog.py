"""Refresh the RSS feed, sitemap, map directory, llms.txt and generated structured data."""
import argparse
import json
import re
from email.utils import parsedate_to_datetime
from html import escape, unescape
from xml.etree import ElementTree as ET

from sync_partials import SITE, html_files

ORIGIN = 'https://burslem.org'
SITE_NAME = 'Burslem Family History'
SITE_SUMMARY = ('An independently edited archive of Burslem family biographies from 1662 to 1923, '
                'drawing on parish registers, service records, court reports and newspapers.')
CATALOG_LD = re.compile(r'<script type="application/ld\+json" data-catalog>.*?</script>', re.S)


def ld_script(data):
    return ('<script type="application/ld+json" data-catalog>'
            + json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
            + '</script>')


def with_catalog_ld(page, data, anchor):
    """Replace the generated JSON-LD block, or add it after the anchor script on first run."""
    if CATALOG_LD.search(page):
        return CATALOG_LD.sub(lambda _: ld_script(data), page, count=1)
    head, tail = page.split(anchor, 1)
    end = tail.index('</script>') + len('</script>')
    return head + anchor + tail[:end] + '\n' + ld_script(data) + tail[end:]


def canonical(route):
    return ORIGIN + ('/' if route == '/index.html' else route.removesuffix('.html'))


def xml(tree):
    ET.indent(tree)
    return ET.tostring(tree, encoding='unicode', xml_declaration=True) + '\n'


def catalog():
    sitemap = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    rss = ET.Element('rss', version='2.0')
    channel = ET.SubElement(rss, 'channel')
    ET.SubElement(channel, 'title').text = 'Burslem Family History'
    ET.SubElement(channel, 'link').text = ORIGIN + '/'
    ET.SubElement(channel, 'description').text = 'Biographies and historical records for the Burslem family.'
    ET.SubElement(channel, 'language').text = 'en'
    people = {}
    details = {}
    pages = {}
    for path in html_files():
        if path.name == '404.html':
            continue
        route = '/' if path.name == 'index.html' else '/' + path.relative_to(SITE).as_posix()
        url = canonical(route)
        entry = ET.SubElement(sitemap, 'url')
        ET.SubElement(entry, 'loc').text = url
        if path.parent != SITE / 'posts':
            continue
        page = path.read_text(encoding='utf-8')
        modified = re.search(r'<meta property="article:modified_time" content="([^"]+)">', page)
        if modified:
            ET.SubElement(entry, 'lastmod').text = modified[1]
        people[route] = unescape(re.search(r'<h1>([^<]+)</h1>', page)[1])
        pages[path] = page
        details[route] = {
            'url': url,
            'title': unescape(re.search(r'<title>([^<]+)</title>', page)[1]),
            'description': unescape(re.search(r'<meta name="description" content="([^"]+)">', page)[1]),
            'image': re.search(r'<meta property="og:image" content="([^"]+)">', page)[1],
            'published': re.search(r'<meta name="rss-published" content="([^"]+)">', page),
            'modified': modified,
        }
        item = ET.SubElement(channel, 'item')
        ET.SubElement(item, 'title').text = unescape(re.search(r'<title>([^<]+)</title>', page)[1])
        ET.SubElement(item, 'link').text = url
        # Preserve identifiers from the original feed for existing subscribers.
        guid = re.search(r'<meta name="rss-guid" content="([^"]+)">', page)
        ET.SubElement(item, 'guid', isPermaLink='false').text = guid[1] if guid else url
        published = re.search(r'<meta name="rss-published" content="([^"]+)">', page)
        if published:
            ET.SubElement(item, 'pubDate').text = published[1]
        ET.SubElement(item, 'description').text = unescape(
            re.search(r'<meta name="description" content="([^"]+)">', page)[1])

    def publication_time(entry):
        date = entry.findtext('pubDate')
        return parsedate_to_datetime(date).timestamp() if date else 0

    for item in sorted(channel.findall('item'), key=publication_time, reverse=True):
        channel.remove(item)
        channel.append(item)

    locations = json.loads((SITE / 'data/locations.geojson').read_text(encoding='utf-8'))
    places = {}
    for feature in locations['features']:
        props = feature['properties']
        lon, lat = feature['geometry']['coordinates']
        if (feature['geometry']['type'] != 'Point' or not (-180 <= lon <= 180 and -90 <= lat <= 90)
                or not props['place'] or not props['role']):
            raise ValueError(f'Invalid location for {props["person"]}')
        route = props['url']
        if people.get(route) != props['person']:
            raise ValueError(f'Unknown biography or mismatched name for {route}')
        places.setdefault(route, []).append(escape(props['place']))
    rows = [f'<li><a href="{escape(route)}">{escape(people[route])}</a> &middot; {" / ".join(names)}</li>'
            for route, names in places.items()]
    map_page = SITE / 'map.html'
    markup, count = re.subn(r'(<ul class="map-fallback-list">).*?</ul>',
                            lambda m: m[1] + '\n' + '\n'.join(rows) + '\n</ul>',
                            map_page.read_text(encoding='utf-8'), flags=re.S)
    if count != 1:
        raise ValueError('Expected one map directory')
    outputs = {SITE / 'sitemap.xml': xml(sitemap), SITE / 'feed.xml': xml(rss), map_page: markup}

    website = {'@id': ORIGIN + '/#website'}
    publisher = {'@id': ORIGIN + '/#organization'}
    for path, page in pages.items():
        route = '/' + path.relative_to(SITE).as_posix()
        info = details[route]
        article = {
            '@type': 'Article', '@id': info['url'] + '#article', 'headline': info['title'],
            'description': info['description'], 'url': info['url'], 'mainEntityOfPage': info['url'],
            'image': info['image'], 'inLanguage': 'en', 'genre': 'Biography',
            'about': {'@id': info['url'] + '#person'}, 'isPartOf': website,
            'publisher': publisher, 'author': publisher,
        }
        if info['published']:
            article['datePublished'] = parsedate_to_datetime(info['published'][1]).isoformat()
        if info['modified']:
            article['dateModified'] = info['modified'][1]
        breadcrumb = {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': SITE_NAME, 'item': ORIGIN + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': people[route], 'item': info['url']}]}
        data = {'@context': 'https://schema.org', '@graph': [article, breadcrumb]}
        outputs[path] = with_catalog_ld(page, data, '<script type="application/ld+json">')

    home_path = SITE / 'index.html'
    home = home_path.read_text(encoding='utf-8')
    collection = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Organization', '@id': ORIGIN + '/#organization', 'name': SITE_NAME, 'url': ORIGIN + '/',
         'logo': ORIGIN + '/images/logo.png.webp',
         'sameAs': ['https://github.com/leojmelsrub/burslem-family']},
        {'@type': 'WebSite', '@id': ORIGIN + '/#website', 'name': SITE_NAME, 'url': ORIGIN + '/',
         'description': SITE_SUMMARY, 'inLanguage': 'en', 'publisher': publisher,
         'potentialAction': {'@type': 'SearchAction', 'target': ORIGIN + '/?q={search_term_string}',
                             'query-input': 'required name=search_term_string'}},
        {'@type': 'CollectionPage', '@id': ORIGIN + '/#collection', 'url': ORIGIN + '/', 'name': SITE_NAME,
         'description': SITE_SUMMARY, 'isPartOf': website, 'about': {'@type': 'Thing', 'name': 'Burslem family'},
         'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(people), 'itemListElement': [
             {'@type': 'ListItem', 'position': index, 'url': details[route]['url'], 'name': people[route]}
             for index, route in enumerate(home_order(home, people), 1)]}}]}
    outputs[home_path] = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>',
                                lambda _: ld_script(collection), home, count=1, flags=re.S)

    lines = [f'# {SITE_NAME}', '', f'> {SITE_SUMMARY}', '',
             'Each biography is a narrative with numbered citations to the original records, a table of key '
             'dates, a family list and the full source list. Dates qualified with c., about or after are '
             'uncertain in the records.', '',
             '## Biographies', '']
    for route in home_order(home, people):
        info = details[route]
        lines.append(f"- [{people[route]}]({info['url']}): {info['description']}")
    lines += ['', '## Other pages', '',
              f'- [Map of family locations]({ORIGIN}/map): places of birth, service, residence and death',
              f'- [Submit a Burslem]({ORIGIN}/submit): send records, corrections or family documents',
              f'- [RSS feed]({ORIGIN}/feed.xml)', '']
    outputs[SITE / 'llms.txt'] = '\n'.join(lines)
    return outputs


def home_order(home, people):
    """Biographies in the order of the homepage cards, which run chronologically."""
    routes = [route for route in re.findall(r'<a class="post-card"[^>]*href="([^"]+)"', home) if route in people]
    return routes + [route for route in people if route not in routes]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    stale = False
    for path, content in catalog().items():
        if not path.exists() or content != path.read_text(encoding='utf-8'):
            stale = True
            if not args.check:
                path.write_text(content, encoding='utf-8')
            print('STALE' if args.check else 'UPDATED', path.name)
    raise SystemExit(int(args.check and stale))
