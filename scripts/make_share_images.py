#!/usr/bin/env python3
"""Draw the 1200x630 social share images for each biography and the homepage.

Needs Pillow (pip install pillow). Run it after adding a person or changing a
name, lifespan or summary, then run sync_catalog.py. The images are committed,
so publishing still has no build step.

Usage:
    python3 scripts/make_share_images.py
"""
import re
from html import unescape

from PIL import Image, ImageDraw, ImageFont

from sync_partials import ROOT, SITE

W, H = 1200, 630
PAPER, INK, FADED, RULE, RUBRIC, LIFE = '#f7f7f4', '#221e1b', '#6b625a', '#d8d4cc', '#a0221e', '#c9c2b8'
AXIS_START, AXIS_SPAN = 1650, 280
FONTS = SITE / 'fonts'
OUT = SITE / 'images' / 'share'
MARGIN = 72


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def lives():
    menu = (ROOT / 'partials' / 'nav-menu.html').read_text(encoding='utf-8')
    pattern = r'<a class="menu-child" ([^>]*)href="/posts/([^"]+)\.html">([^<]+)</a>'
    for attributes, slug, name in re.findall(pattern, menu):
        values = dict(re.findall(r'data-([a-z]+)(?:="([^"]*)")?', attributes))
        yield {'slug': slug, 'name': unescape(name), 'born': int(values['born']), 'died': int(values['died']),
               'circa': 'circa' in values, 'open': 'open' in values, 'years': values['years']}


def wrap(draw, text, face, width):
    lines, line = [], ''
    for word in text.split():
        trial = (line + ' ' + word).strip()
        if draw.textlength(trial, font=face) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line]


def scale(draw, people, current, top, height):
    left, right = MARGIN, W - MARGIN
    x = lambda year: left + (year - AXIS_START) / AXIS_SPAN * (right - left)
    for year in range(AXIS_START, AXIS_START + AXIS_SPAN, 50):
        draw.line([(x(year), top), (x(year), top + height)], fill=RULE, width=1)
        draw.text((x(year) + 6, top + height + 8), str(year), font=font('im-fell-english-v14.woff2', 22), fill=FADED)
    draw.line([(left, top + height), (right, top + height)], fill=RULE, width=1)
    step = (height - 16) / max(1, len(people) - 1)
    for index, life in enumerate(people):
        y = top + 8 + index * step
        if life is current:
            continue
        draw.line([(x(life['born']), y), (x(life['died']), y)], fill=RUBRIC if current is None else LIFE,
                  width=4 if current is None else 3)
    if current:
        y = top + 8 + people.index(current) * step
        a, b = x(current['born']), x(current['died'])
        draw.line([(a, y), (b, y)], fill=RUBRIC, width=6)
        for end, uncertain in ((a, current['circa']), (b, current['open'])):
            if uncertain:
                continue
            draw.line([(end, y - 11), (end, y + 11)], fill=RUBRIC, width=3)


def header(image, draw):
    crest = Image.open(SITE / 'images' / 'crest.png').convert('RGBA')
    crest.thumbnail((40, 52))
    image.paste(crest, (MARGIN, 54), crest)
    draw.text((MARGIN + 56, 62), 'Burslem Family History', font=font('im-fell-english-v14.woff2', 30), fill=INK)


def card(life, people, summary):
    image = Image.new('RGB', (W, H), PAPER)
    draw = ImageDraw.Draw(image)
    header(image, draw)
    size = 92
    face = font('im-fell-english-v14.woff2', size)
    lines = wrap(draw, life['name'], face, W - 2 * MARGIN)
    while len(lines) > 2:
        size -= 8
        face = font('im-fell-english-v14.woff2', size)
        lines = wrap(draw, life['name'], face, W - 2 * MARGIN)
    y = 150
    for line in lines:
        draw.text((MARGIN, y), line, font=face, fill=INK)
        y += int(size * 1.02)
    draw.text((MARGIN, y + 12), life['years'], font=font('im-fell-english-v14.woff2', 44), fill=RUBRIC)
    draw.text((MARGIN, y + 74), summary, font=font('im-fell-english-italic-v14.woff2', 34), fill=FADED)
    scale(draw, people, life, 470, 92)
    return image


def home(people):
    image = Image.new('RGB', (W, H), PAPER)
    draw = ImageDraw.Draw(image)
    mark = Image.open(SITE / 'images' / 'burslem-wordmark.webp').convert('RGBA')
    mark.thumbnail((560, 260))
    image.paste(mark, (MARGIN - 4, 70), mark)
    draw.text((MARGIN, 70 + mark.height + 18), 'Family History, 1662\u20131923', font=font('im-fell-english-italic-v14.woff2', 44),
              fill=FADED)
    scale(draw, people, None, 420, 110)
    return image


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    people = list(lives())
    for life in people:
        page = (SITE / 'posts' / f"{life['slug']}.html").read_text(encoding='utf-8')
        summary = unescape(re.search(r'<p class="standfirst">([^<]+)</p>', page)[1])
        card(life, people, summary).save(OUT / f"{life['slug']}.png", optimize=True)
        print('WROTE', f"images/share/{life['slug']}.png")
    home(people).save(OUT / 'home.png', optimize=True)
    print('WROTE images/share/home.png')


if __name__ == '__main__':
    main()
