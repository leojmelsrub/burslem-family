# Burslem Family History

[Burslem Family History](https://burslem.org/) is an independently edited
archive of family biographies. The project began with Squarespace exports.
Their original HTML and text are preserved in `ss_posts_html/` and
`ss_posts_txt/`. The finished articles live in `site/posts/`. The site
serves those HTML files directly, so a reader can follow a biography link
without waiting for a client-side router or a database.

## Local setup

Open the folder that contains this file and `CLAUDE.md`. Use Python 3.9+
and a recent Node.js with npm. No dependency install is needed to run the
site or the project checks. The optional validators and minifiers in the
lockfile can be installed with `npm ci`.

```sh
npm test
npm start
```

Open [the local site](http://127.0.0.1:8000/) and stop the server with
Ctrl+C. With Python alone, use `python3 -m http.server 8000 --bind 127.0.0.1 --directory site`.
The local server uses filenames and serves its own errors. Open
[the 404 design](http://127.0.0.1:8000/404.html) directly to preview it.
Test redirects and response headers on Cloudflare.

To work in Claude Code, run `claude` in the same folder. The project
instructions are in [CLAUDE.md](CLAUDE.md). The local Git checkout retains
history. An extracted handoff ZIP contains the working files only.
Keep the full folder together and publish only `site/`.

## How it works

| Area | Implementation |
| --- | --- |
| Home | `site/index.html` contains the hero, century buttons and the register of lives. Each card draws its lifespan on a shared 1650 to 1930 scale from its `--born` and `--died` style values. `site/assets/app.js` combines query and century filters and handles searches from other pages via the q parameter. |
| Navigation | `partials/` holds the header, slide-out menu and footer. A Python script embeds them into each page. The menu supports keyboard focus, Escape, the backdrop and swipe dismissal. |
| Reading | The shared stylesheet supplies typography (IM Fell English and Source Serif 4, self-hosted in `site/fonts/`), the register and responsive layout. The script builds a table of contents for articles with at least three h2 elements with IDs, a lifespan scale from the menu's `data-born` and `data-died` values, source notes that open from citation numbers, reading progress and a return-to-top button. |
| Map | `site/map.html` uses Mapbox GL JS and `site/data/locations.geojson`. People with identical coordinates share a popup. An HTML directory remains available when the map or location request fails. Points can represent towns rather than exact buildings. |
| Contributions | `site/submit.html` collects text and contact details. `site/assets/submit.js` requests a reCAPTCHA token before submitting to Formspree. No form entry is automatically published. The form has no file upload field. |
| Discovery | Each article has a canonical URL, a visible breadcrumb and standfirst, social descriptions, a share image and hand-written Person JSON-LD with an `@id` and documented family links (`parent`, `children`, `sibling`, `relatedTo`). The catalog script produces `site/feed.xml`, `site/sitemap.xml`, `site/llms.txt`, the map directory and the generated `data-catalog` JSON-LD (Article and BreadcrumbList on each biography, Organization, WebSite and ItemList on the homepage). `scripts/make_share_images.py` draws the 1200x630 images in `site/images/share/` and needs Pillow. The robots file advertises the sitemap. GA4 is included on the public pages. |
| Delivery | The Git remote is [leojmelsrub/burslem-family](https://github.com/leojmelsrub/burslem-family). The project serves `site/` on Cloudflare. `wrangler.jsonc` points to this folder. `_redirects` maps historical filenames and `_headers` sets cache policy. `site/404.html` provides the missing-page response. |
| Caching | On HTTPS the service worker caches core assets and previously visited pages. It checks the network first for pages and map data. It skips non-GET and external requests. The CSS and JS version and worker cache number must agree. |

## Adding a biography

### 1. Review the evidence

Start with family notes, parish registers, service records, census entries,
obituaries or an incoming contribution. Search existing posts and the
archived exports for spelling variants, relatives and dates. Compare
identities before treating someone as a new person. Retain a source for
each claim and record conflicting accounts. Keep private working notes
outside the public folder. The local `research-private/` directory is
ignored by Git. Only share information that is appropriate for publication.

A useful intake record looks like this.

```text
Name and known variants
Distinguishing dates, occupations and relatives
Proposed slug and century for browsing
One-sentence homepage summary
Events in chronological order, each with date, place, source and confidence
Relevant map locations, with role, longitude, latitude and precision
Source citations, archive references and permitted links
Images, permissions, credits and alt text
Unresolved questions and details to withhold
```

A useful first request for Claude Code is "Read CLAUDE.md and review the
records I provide. Compare the person with existing biographies. Give me
a sourced chronology, identify uncertainties, and draft a biography for
review. Keep it local."

### 2. Prepare the page

1. Select a unique, lowercase hyphenated slug. Use a year or other
   distinguishing detail if two individuals share a name. Keep drafts
   outside `site/` until they are ready to be included.
2. Use `site/posts/reverend-daniel-burslem-ma.html` as a structural example.
   For a new file replace the title, descriptions, social titles, URLs,
   JSON-LD, article, dates, facts, sources and related links. Keep the
   shared partial markers and versioned asset tags. Delete the copied
   `rss-guid` tag so the new canonical URL becomes its unique identifier.
   Set `rss-published` to the actual publication date in RFC 2822 format
   with a time zone. Omit the tag until a date is known.
3. Use one plain-text h1 for the display name and a metadata paragraph for
   dates. Write a short introduction, a chronological narrative under
   descriptive h2 headings with stable unique IDs, a facts table, actual
   sources and relevant links. Retain the article's `bio-theme` class.
   A generic invitation to contribute is not a citation.
   Cite each claim with `<sup class="cite"><a href="#source-4" id="cite-4-1"
   aria-label="Source 4">4</a></sup>` and list the source as
   `<li id="source-4" value="4">` in `<ol class="source-list">`. Keep the
   original citation wording in `.source-text` and put editorial comments
   in `.source-note`. Use a dagger and `#source-unnumbered` for details the
   family record states without a source, and letters for outside sources
   added by the site. The script opens a cited source beside the text.
   After a substantial revision update `article:modified_time` and the
   visible revised date. The catalog script copies it to the sitemap.
4. Use the same display name in the Person object, menu, card and map.
   Keep the description identical across the description, Open Graph,
   Twitter and Person fields. Escape HTML and use valid JSON. Omit
   uncertain machine-readable dates. Preserve qualifications in the prose.
5. A file named `site/posts/example-name.html` uses internal links of
   `/posts/example-name.html` and a public canonical URL of
   `https://burslem.org/posts/example-name`. This follows
   [Cloudflare Pages routing](https://developers.cloudflare.com/pages/configuration/serving-pages/).
   For an existing page, preserve its identifiers and add redirects if a
   move is unavoidable.

### 3. Connect it to the collection

Add a card inside `[data-post-list]` in `site/index.html` in chronological
order and a link inside `.menu-pages` in `partials/nav-menu.html`.
Adapt these illustrative entries to the real person.

```html
<a class="post-card" data-century="1800s" style="--born:1820;--died:1890" id="posts-example-name-html" href="/posts/example-name.html"><h2>Example Name</h2><p class="post-years">1820–1890</p><p class="post-snippet">One short, distinctive sentence.</p><span class="lifeline" aria-hidden="true"></span></a>
<a class="menu-child" data-born="1820" data-died="1890" data-years="1820–1890" href="/posts/example-name.html">Example Name</a>
```

Add `data-circa` to both entries when the birth year is approximate and `data-open` when the death is only bounded (for example "after 1910"); the lifeline then draws a dotted start or a fading end. Give the page a `<p class="standfirst">` after the metadata line, a breadcrumb like the existing posts, and a Person `@id` of the canonical URL plus `#person`. Add family links to the Person only when the biography states them. Add a matching timeline chip if this introduces a new century. Update
relevant related-person links in both directions where appropriate.

For each documented place add a Point feature to the GeoJSON collection.
Use `[longitude, latitude]` in decimal degrees. Include `person`, `place`,
`role` and `url` in properties. Check coordinates and distinguish a
birthplace, baptism, marriage, residence and place of death. Skip
unconfirmed points. Existing points were not independently geocoded in
this handoff.

### 4. Synchronize and verify

```sh
python3 scripts/sync_partials.py
python3 scripts/make_share_images.py
python3 scripts/sync_catalog.py
npm test
```

For changed CSS, JS or cached images run `python3 scripts/bump_version.py`
once before the final test. To inspect without writing, both sync scripts
accept `--check`. The checks cover shared markup, local links, IDs, menu
and card coverage, metadata, JavaScript syntax, feed and sitemap output,
location references, redirect targets and cache versions. They cannot
verify historical claims or third-party account settings.

Preview the name search and century filter together, slide-out menu,
article anchors, related links and map on a narrow phone and a desktop.
Check that no copied metadata or unrelated person's facts remain.
Review the diff and any untracked files. Include the scripts, partials
and generated outputs in the same change.

## Publishing

The intended workflow is GitHub to Cloudflare Pages, with `site` as the
output directory and no build command. Check the connected project and
production branch in Cloudflare before publishing. After deployment,
test the public URLs, an old redirect, a missing URL, the RSS feed,
map markers and a consented test submission. Mapbox origin restrictions,
reCAPTCHA domain registration, Formspree verification and GA4 collection
are managed outside this repository.
