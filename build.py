#!/usr/bin/env python3
"""
Build script for the MH11 static portfolio site.
Generates a clean, host-ready production package in ./dist/.
"""

import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

ERROR_PAGES = [
    "400.html", "401.html", "403.html", "404.html", "405.html",
    "408.html", "413.html", "414.html", "415.html", "429.html",
    "500.html", "501.html", "502.html", "503.html", "504.html",
]

VERBATIM_COPY = [
    ".htaccess",
    ".well-known/security.txt",
    "favicon.ico",
    "robots.txt",
    "sitemap.xml",
    "css/vuetify.min.css",
    "js/vue.js",
    "js/vuetify.js",
    "js/aos.js",
]

EXCLUDED_ASSETS = {"mh11.png"}


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    path.write_bytes(normalized.encode("utf-8"))


def copy_lf_or_binary(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in {".png", ".ico", ".gif", ".woff2"}:
        shutil.copy2(src, dst)
    else:
        text = src.read_text(encoding="utf-8")
        write_lf(dst, text)


def minify_css(css: str) -> str:
    # Remove block comments (preserve /*! ... */ if any)
    out = re.sub(r"/\*(?!\!)[\s\S]*?\*/", " ", css)
    # Collapse whitespace
    out = re.sub(r"\s+", " ", out)
    # Remove whitespace around structural punctuation where safe
    out = re.sub(r"\s*([{};,])\s*", r"\1", out)
    out = re.sub(r"\s*:\s*", ":", out)
    # Ensure space around @media and 'and ('
    out = re.sub(r"@media\b\s*", "@media ", out)
    out = re.sub(r"and\(", "and (", out)
    # Remove trailing semicolon before '}'
    out = out.replace(";}", "}")
    return out.strip() + "\n"


def strip_js_comments_and_indent(js: str) -> str:
    """Token-aware comment and blank-line stripper that preserves strings and regex literals."""
    out = []
    i = 0
    n = len(js)
    state = "code"  # code | sq | dq | line_comment | block_comment
    prev_non_ws = ""

    while i < n:
        ch = js[i]
        nxt = js[i + 1] if i + 1 < n else ""

        if state == "code":
            if ch == "'" or ch == '"':
                state = "sq" if ch == "'" else "dq"
                out.append(ch)
                prev_non_ws = ch
            elif ch == "/" and nxt == "/":
                state = "line_comment"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block_comment"
                i += 1
            elif ch == "/" and prev_non_ws in ("", "(", ",", "=", ":", "[", "!", "&", "|", "?", "{", "}", ";", "\n"):
                # Regex literal: consume until unescaped / (handling [...])
                out.append(ch)
                i += 1
                in_class = False
                while i < n:
                    rc = js[i]
                    out.append(rc)
                    if rc == "\\" and i + 1 < n:
                        i += 1
                        out.append(js[i])
                    elif rc == "[":
                        in_class = True
                    elif rc == "]":
                        in_class = False
                    elif rc == "/" and not in_class:
                        break
                    i += 1
                prev_non_ws = "/"
            else:
                out.append(ch)
                if not ch.isspace():
                    prev_non_ws = ch
        elif state == "sq":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                out.append(js[i])
            elif ch == "'":
                state = "code"
        elif state == "dq":
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                out.append(js[i])
            elif ch == '"':
                state = "code"
        elif state == "line_comment":
            if ch == "\n":
                state = "code"
                out.append("\n")
        elif state == "block_comment":
            if ch == "*" and nxt == "/":
                state = "code"
                out.append(" ")
                i += 1
        i += 1

    lines = [line.strip() for line in "".join(out).splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines) + "\n"


def minify_html(html: str) -> str:
    # Strip HTML comments
    out = re.sub(r"<!--[\s\S]*?-->", "", html)
    # Collapse leading/trailing whitespace per line while preserving inline spacing
    lines = [line.strip() for line in out.splitlines()]
    lines = [line for line in lines if line]
    out = "\n".join(lines)
    # Collapse newlines between non-inline structural tags (preserving spaces around inline tags like <a>, <span>, <small>)
    block_tags = "html|head|body|meta|link|title|noscript|style|div|header|main|section|nav|footer|v-app|v-row|v-col|v-card|v-card-text|v-footer|v-spacer|v-btn|h1|h2|h3|p|br|script"
    out = re.sub(rf"(</?(?:{block_tags})\b[^>]*>)\n+(</?(?:{block_tags})\b[^>]*>)", r"\1\2", out, flags=re.I)
    # Repeat once to catch consecutive tag boundaries
    out = re.sub(rf"(</?(?:{block_tags})\b[^>]*>)\n+(</?(?:{block_tags})\b[^>]*>)", r"\1\2", out, flags=re.I)
    return out.strip() + "\n"


def clean_dir(path: Path) -> None:
    if not path.exists():
        path.mkdir(parents=True)
        return
    for child in path.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def build() -> None:
    clean_dir(DIST)

    # 1. Copy verbatim files
    for rel in VERBATIM_COPY:
        copy_lf_or_binary(ROOT / rel, DIST / rel)

    # 2. Copy fonts
    for font in sorted((ROOT / "fonts").iterdir()):
        if font.is_file():
            copy_lf_or_binary(font, DIST / "fonts" / font.name)

    # 3. Copy runtime assets (excluding source-only artwork)
    for asset in sorted((ROOT / "assets").iterdir()):
        if asset.is_file() and asset.name not in EXCLUDED_ASSETS:
            copy_lf_or_binary(asset, DIST / "assets" / asset.name)

    # 4. Minify custom CSS
    for css_rel in ["css/style.css", "css/error.css", "css/aos.css"]:
        css_src = (ROOT / css_rel).read_text(encoding="utf-8")
        write_lf(DIST / css_rel, minify_css(css_src))

    # 5. Strip comments/whitespace in custom JS
    for js_rel in ["js/main.js", "js/preload.js", "js/typing.js"]:
        js_src = (ROOT / js_rel).read_text(encoding="utf-8")
        write_lf(DIST / js_rel, strip_js_comments_and_indent(js_src))

    # 6. Minify HTML files
    for html_rel in ["index.html", *ERROR_PAGES]:
        html_src = (ROOT / html_rel).read_text(encoding="utf-8")
        write_lf(DIST / html_rel, minify_html(html_src))

    verify_dist()


def verify_dist() -> None:
    # A. Ensure no dev files leaked into dist
    forbidden = {"README.md", "LICENSE", ".gitignore", "build.py", "assets/mh11.png"}
    for f in forbidden:
        assert not (DIST / f).exists(), f"Forbidden file present in dist: {f}"

    # B. Ensure no inline scripts in HTML and all local asset links resolve
    for html_path in sorted(DIST.glob("*.html")):
        content = html_path.read_text(encoding="utf-8")
        inline_scripts = re.findall(r"<script\b(?![^>]*\bsrc=)[^>]*>", content, re.I)
        assert not inline_scripts, f"CSP violation: inline <script> in {html_path.name}"
        for m in re.findall(r'(?:href|src|content)="([^"]+)"', content):
            if m.startswith(("http://", "https://", "#", "mailto:", "tel:", "'", "/")):
                if m.startswith("/") and len(m) > 1:
                    assert (DIST / m.lstrip("/")).exists(), f"Missing target {m} in {html_path.name}"
                continue
            if not (m.startswith(("assets/", "css/", "js/", "fonts/")) or m.endswith((".html", ".ico", ".xml", ".txt", ".webmanifest"))):
                continue
            assert (DIST / m).exists(), f"Missing target {m} in {html_path.name}"

    # C. Validate XML and JSON in dist
    ET.parse(DIST / "sitemap.xml")
    ET.parse(DIST / "assets" / "browserconfig.xml")
    manifest = json.loads((DIST / "assets" / "site.webmanifest").read_text(encoding="utf-8"))
    for icon in manifest.get("icons", []):
        assert (DIST / icon["src"].lstrip("/")).exists(), f"Missing icon {icon['src']}"

    # D. Validate JS syntax and Vue template compilation with Node if available
    node = shutil.which("node")
    if node:
        for js_file in sorted((DIST / "js").glob("*.js")):
            res = subprocess.run([node, "--check", str(js_file)], capture_output=True, text=True)
            assert res.returncode == 0, f"JS syntax error in {js_file.name}: {res.stderr}"

        vue_check = (
            "const fs=require('fs');"
            "global.document={createElement:()=>({set innerHTML(v){this._h=String(v);},"
            "get textContent(){return this._h.replace(/&amp;/g,'&').replace(/&lt;/g,'<')"
            ".replace(/&gt;/g,'>').replace(/&quot;/g,'\"').replace(/&copy;/g,'\\u00a9');}})};"
            "const Vue=require(process.argv[1]);"
            "const h=fs.readFileSync(process.argv[2],'utf8');"
            "const s=h.indexOf('<div id=\"app\">'),e=h.indexOf('</div><noscript>');"
            "if(s===-1||e===-1)throw new Error('Missing #app bounds');"
            "const r=Vue.compile(h.slice(s,e+6));"
            "if(r.errors&&r.errors.length)throw new Error(JSON.stringify(r.errors));"
            "if(typeof r.render!=='function')throw new Error('Invalid Vue render fn');"
        )
        res = subprocess.run(
            [node, "-e", vue_check, str(DIST / "js" / "vue.js"), str(DIST / "index.html")],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, f"Vue template compile failed: {res.stderr}"

    # E. Print summary
    total_bytes = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    file_count = sum(1 for p in DIST.rglob("*") if p.is_file())
    print(f"Build succeeded: {file_count} files, {total_bytes:,} bytes in {DIST}")


if __name__ == "__main__":
    build()
