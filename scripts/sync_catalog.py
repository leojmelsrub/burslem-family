"""Refresh the RSS feed, sitemap and accessible map directory from published pages."""
import argparse
import json
import re
from email.utils import parsedate_to_datetime
from html import escape, unescape
from xml.etree import ElementTree as ET

from sync_partials import SITE, html_files

ORIGIN = 'https://burslem.org'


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
    for path in html_files():
        if path.name == '404.html':
            continue
        route = '/' if path.name == 'index.html' else '/' + path.relative_to(SITE).as_posix()
        url = canonical(route)
        ET.SubElement(ET.SubElement(sitemap, 'url'), 'loc').text = url
        if path.parent != SITE / 'posts':
            continue
        page = path.read_text(encoding='utf-8')
        people[route] = unescape(re.search(r'<h1>([^<]+)</h1>', page)[1])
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
    return {SITE / 'sitemap.xml': xml(sitemap), SITE / 'feed.xml': xml(rss), map_page: markup}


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
