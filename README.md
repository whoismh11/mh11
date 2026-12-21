# MH11 Template

Personal website template of **Mohammad Hadadpour (MH11)**, Founder, CEO &
Developer of **[NaaB Tech](https://naabtech.ir)** — Linux, servers,
cybersecurity and IT infrastructure.

- [Preview](https://mh11.ir)

## Features

- Single-page portfolio: Skills, NaaB Tech (company) section, Recent Works,
  Hobbies and Contact sections
- All page content is driven by one config object (`window.PortfolioConfig`
  in `js/main.js`) — edit that file to customize the whole site
- Dark terminal-style theme (`#19c113` on black, Source Code Pro)
- Scroll animations via [AOS](https://michalsnik.github.io/aos/)
- Self-contained: no external requests at runtime (fonts, icons and
  libraries are vendored locally)
- Custom static error pages (`400.html` … `504.html`) with no JavaScript,
  wired up through `.htaccess` `ErrorDocument` directives
- Responsive, with `prefers-reduced-motion` support

## Tech stack

| Library | Version | File |
| --- | --- | --- |
| Vue | 2.7.16 (production build) | `js/vue.js` |
| Vuetify | 2.6.13 (production build) | `js/vuetify.js` |
| AOS | — (vendored build) | `js/aos.js` |

Vue 2 and Vuetify 2 are end-of-life upstream; they are pinned to the last
2.x releases here. The site intentionally does not block right-click or
DevTools shortcuts — front-end code is delivered to the browser anyway, and
such blocks only hinder legitimate visitors.

Performance note: Vuetify is vendored as a full build (no bundler step), so
its CSS/JS dominate the page weight. Splitting it à-la-carte or migrating
off Vue 2 are the known paths to a materially lighter page; everything else
(production library builds, font preloads, gzip + 7-day caching in
`.htaccess`) is already applied.

## Customization

Edit `window.PortfolioConfig` in `js/main.js`:

- `name`, `jobTitle`, `jobDescription` — header content
- `skills[]`, `works[]` (with `link` and optional `tag`), `hobbies[]` —
  card sections; works cards are rendered as real links (`<a target="_blank">`)
- `naab` — the NaaB Tech company section (description, `focusAreas[]`,
  `links[]`); omit it and the section disappears
- `contacts.links[]` — social buttons (GitHub, LinkedIn, …)

Shared preview image: replace `assets/mh11.png` and regenerate
`assets/og-image.png` (1200×630) so the `og:image` dimensions stay truthful:

```python
from PIL import Image

src = Image.open("assets/mh11.png").convert("RGBA")  # source, e.g. 1912x944
resized = src.resize((1200, round(src.height * 1200 / src.width)), Image.LANCZOS)
canvas = Image.new("RGBA", (1200, 630), (0, 0, 0, 255))
canvas.alpha_composite(resized, (0, (630 - resized.height) // 2))
canvas.convert("RGB").save("assets/og-image.png", optimize=True)
```

## Project structure

```text
├── index.html            # portfolio page (Vue in-DOM templates)
├── 4xx.html / 5xx.html   # static error pages (no JS)
├── favicon.ico           # root shortcut icon
├── css/                  # vuetify, aos, style.css, error.css
├── js/                   # vue, vuetify, aos, main.js, typing.js, preload.js
├── fonts/                # Source Code Pro / Press Start 2P (woff2 subsets)
├── assets/               # favicons, manifest, og-image, cursor.gif
├── .well-known/security.txt
├── robots.txt / sitemap.xml
├── build.py              # builds host-ready upload bundle into dist/
└── .htaccess             # Apache: HTTPS/www redirect, security headers,
                          # compression, caching, sensitive-file deny-list
```

## Build & Deployment

Run `python build.py` to generate a clean, minified, host-ready bundle in
`dist/` (containing only the runtime site files to upload to your web root,
excluding repo metadata and `assets/mh11.png`).

Any static host works. On Apache, `.htaccess` is picked up automatically;
it assumes the site is served from the document root (`mh11.ir`).
Note on the Content-Security-Policy in `.htaccess`: the Vue 2 full build
compiles in-DOM templates with `new Function` and Vuetify sets inline
styles, so the policy must allow `'unsafe-eval'` for scripts and
`'unsafe-inline'` for styles. If you move to another server (nginx, CDN
rules, …), replicate: HTTPS redirect, `www` → apex, the security headers,
7-day asset caching, and the `ErrorDocument` mapping. One setting cannot
live in `.htaccess`: add `TraceEnable off` to `httpd.conf`/vhost to disable
HTTP TRACE (Apache core answers TRACE before per-directory rules run;
verified on Apache 2.4.72).

## License

GNU Affero General Public License v3.0 — see [LICENSE](LICENSE).
