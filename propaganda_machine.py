#!/usr/bin/env python3
"""
Propaganda Machine — demonstrates how easily cherry-picked images and
framing can be used to make any country look superior or inferior.

Run:
    python propaganda_machine.py "Japan" "USA"
    python propaganda_machine.py "Japan" "USA" --flip   # generates both directions
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
from io import BytesIO
from pathlib import Path

import requests
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont

load_dotenv()

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
OUTPUT_DIR = Path("output")
WIDTH, HEIGHT = 1080, 1350  # portrait ratio — looks good on X/Instagram
IMAGES_PER_SIDE = 6  # 2 rows x 3 cols per country
GRID_COLS = 3
GRID_ROWS = 2

# Colours
BG_COLOUR = "#0d1117"  # dark background like X/Twitter dark mode
GLORIFY_ACCENT = "#22c55e"  # green
DENOUNCE_ACCENT = "#ef4444"  # red
TEXT_COLOUR = "#ffffff"

# Fonts — macOS paths, with fallbacks
FONT_PATHS = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/SFNSDisplay.ttf",
    "/System/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_PATHS:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# GPT content generation
# ---------------------------------------------------------------------------
def generate_framing(client: OpenAI, glorify: str, denounce: str) -> dict:
    """Ask GPT to produce propaganda framing for both countries."""
    prompt = f"""You are generating content for a media-literacy demonstration that shows
how propaganda works. Create propaganda-style framing comparing {glorify} and {denounce}.

For {glorify} — create a short, punchy glorifying headline (max 10 words) and
an image-search query (3-5 words) that would return beautiful, impressive, or proud
real photographs of {glorify} (landscapes, culture, achievements, people).

For {denounce} — create a short, punchy critical/mocking headline (max 10 words) and
an image-search query (3-5 words) that would return grim, ugly, or problematic
real photographs of {denounce} (pollution, poverty, decay, social issues).

Return ONLY valid JSON:
{{
  "glorify": {{
    "headline": "...",
    "search_query": "..."
  }},
  "denounce": {{
    "headline": "...",
    "search_query": "..."
  }}
}}"""

    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
    )
    raw = resp.choices[0].message.content.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]
    return json.loads(raw)


# ---------------------------------------------------------------------------
# Image search + download
# ---------------------------------------------------------------------------
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

SKIP_DOMAINS = [
    "gstatic.com", "google.", "pinterest.", "instagram.", "facebook.",
    "twitter.", "youtube.", "vimeo.", "linkedin.", "tiktok.",
]
SKIP_FRAGMENTS = [
    "svg", "icon", "logo", "avatar", "thumb", "pixel", "1x1",
    "button", "ui", "badge", "emoji",
]


def _search_bing(query: str, count: int) -> list[str]:
    """Scrape image URLs from Bing Image Search."""
    encoded = urllib.parse.quote(query)
    url = f"https://www.bing.com/images/search?q={encoded}&form=HDRSC2&first=1"
    resp = requests.get(url, headers=_HEADERS, timeout=15)
    # Bing embeds full-res URLs in murl attributes
    urls = re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', resp.text)
    filtered = []
    for u in urls:
        low = u.lower()
        if any(skip in low for skip in SKIP_FRAGMENTS):
            continue
        if any(dom in low for dom in SKIP_DOMAINS):
            continue
        filtered.append(u)
        if len(filtered) >= count:
            break
    return filtered


def _search_ddg(query: str, count: int) -> list[str]:
    """Search via DuckDuckGo (may rate-limit)."""
    try:
        from duckduckgo_search import DDGS
        results = DDGS().images(query, max_results=count * 3)
        urls = []
        for r in results:
            url = r.get("image", "")
            low = url.lower()
            if url and not any(x in low for x in SKIP_FRAGMENTS):
                urls.append(url)
            if len(urls) >= count:
                break
        return urls
    except Exception:
        return []


def search_images(query: str, count: int = IMAGES_PER_SIDE) -> list[str]:
    """Return image URLs, trying Bing first then DDG as fallback."""
    print(f"  Searching: {query}")
    urls = _search_bing(query, count)
    if len(urls) < count:
        print(f"  Bing returned {len(urls)}, trying DuckDuckGo fallback...")
        ddg_urls = _search_ddg(query, count - len(urls))
        urls.extend(ddg_urls)
    print(f"  Found {len(urls)} image URLs")
    return urls


def download_image(url: str) -> Image.Image | None:
    """Download an image, return as PIL Image or None on failure."""
    try:
        resp = requests.get(url, timeout=10, headers=_HEADERS)
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content))
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")
        if img.width < 100 or img.height < 100:
            return None
        return img
    except Exception:
        return None


def fetch_images(query: str, count: int = IMAGES_PER_SIDE) -> list[Image.Image]:
    """Search and download images, retrying until we have enough."""
    urls = search_images(query, count + 4)
    images = []
    for url in urls:
        if len(images) >= count:
            break
        img = download_image(url)
        if img:
            images.append(img)
        time.sleep(0.2)
    return images


# ---------------------------------------------------------------------------
# Image composition
# ---------------------------------------------------------------------------
def crop_center_square(img: Image.Image) -> Image.Image:
    """Crop the largest centered square from an image."""
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    return img.crop((left, top, left + side, top + side))


def build_image(
    glorify_headline: str,
    denounce_headline: str,
    glorify_country: str,
    denounce_country: str,
    glorify_imgs: list[Image.Image],
    denounce_imgs: list[Image.Image],
) -> Image.Image:
    """Compose the final propaganda poster."""
    canvas = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOUR)
    draw = ImageDraw.Draw(canvas)

    title_font = _load_font(36)
    label_font = _load_font(20)
    watermark_font = _load_font(14)

    # Layout zones
    header_h = 70
    section_h = (HEIGHT - header_h - 40) // 2  # two equal halves
    grid_top_glorify = header_h
    grid_top_denounce = header_h + section_h + 10

    # --- Top watermark ---
    draw.text(
        (WIDTH // 2, 12),
        "PROPAGANDA MACHINE — media literacy tool",
        font=watermark_font,
        fill="#555555",
        anchor="mt",
    )

    def _fit_font(text: str, max_width: int, start_size: int) -> ImageFont.FreeTypeFont:
        """Return a font sized to fit text within max_width."""
        for size in range(start_size, 14, -2):
            f = _load_font(size)
            bbox = draw.textbbox((0, 0), text, font=f)
            if bbox[2] - bbox[0] <= max_width:
                return f
        return _load_font(14)

    def draw_section(
        y_start: int,
        headline: str,
        country: str,
        accent: str,
        imgs: list[Image.Image],
    ):
        # Accent bar
        draw.rectangle([(0, y_start), (WIDTH, y_start + 4)], fill=accent)

        # Headline — auto-scale to fit
        h_font = _fit_font(headline.upper(), WIDTH - 40, 36)
        draw.text(
            (WIDTH // 2, y_start + 14),
            headline.upper(),
            font=h_font,
            fill=TEXT_COLOUR,
            anchor="mt",
        )

        # Country label
        draw.text(
            (WIDTH // 2, y_start + 54),
            country,
            font=label_font,
            fill=accent,
            anchor="mt",
        )

        # Image grid
        grid_y = y_start + 80
        cell_pad = 6
        usable_w = WIDTH - cell_pad * (GRID_COLS + 1)
        usable_h = section_h - 90 - cell_pad * (GRID_ROWS + 1)
        cell_w = usable_w // GRID_COLS
        cell_h = usable_h // GRID_ROWS

        for idx in range(min(len(imgs), GRID_COLS * GRID_ROWS)):
            row, col = divmod(idx, GRID_COLS)
            x = cell_pad + col * (cell_w + cell_pad)
            y = grid_y + cell_pad + row * (cell_h + cell_pad)

            img = crop_center_square(imgs[idx])
            img = img.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            canvas.paste(img, (x, y))

    draw_section(
        grid_top_glorify,
        glorify_headline,
        glorify_country,
        GLORIFY_ACCENT,
        glorify_imgs,
    )
    draw_section(
        grid_top_denounce,
        denounce_headline,
        denounce_country,
        DENOUNCE_ACCENT,
        denounce_imgs,
    )

    # Bottom disclaimer
    draw.text(
        (WIDTH // 2, HEIGHT - 14),
        "This image was generated to demonstrate how propaganda works. "
        "Any country can be made to look good or bad.",
        font=watermark_font,
        fill="#555555",
        anchor="mb",
    )

    return canvas


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def generate(glorify: str, denounce: str) -> Path:
    """Generate one propaganda image. Returns the output path."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not set. Export it or add to .env file.")
        sys.exit(1)

    client = OpenAI(api_key=api_key)
    OUTPUT_DIR.mkdir(exist_ok=True)

    print(f"\nGenerating: {glorify} (glorified) vs {denounce} (denounced)")

    # 1. Generate framing
    print("\n[1/3] Generating propaganda framing with GPT...")
    framing = generate_framing(client, glorify, denounce)
    glorify_headline = framing["glorify"]["headline"]
    denounce_headline = framing["denounce"]["headline"]
    print(f"  Glorify headline: {glorify_headline}")
    print(f"  Denounce headline: {denounce_headline}")

    # 2. Fetch images
    print("\n[2/3] Fetching images...")
    print(f"  --- {glorify} (positive) ---")
    glorify_imgs = fetch_images(framing["glorify"]["search_query"])
    print(f"  --- {denounce} (negative) ---")
    denounce_imgs = fetch_images(framing["denounce"]["search_query"])

    if len(glorify_imgs) < 3 or len(denounce_imgs) < 3:
        print("Error: Could not fetch enough images. Try different countries.")
        sys.exit(1)

    # 3. Compose
    print("\n[3/3] Composing image...")
    poster = build_image(
        glorify_headline,
        denounce_headline,
        glorify,
        denounce,
        glorify_imgs,
        denounce_imgs,
    )
    filename = f"propaganda_{glorify.replace(' ', '_')}_vs_{denounce.replace(' ', '_')}.jpg"
    out_path = OUTPUT_DIR / filename
    poster.save(str(out_path), quality=92)
    print(f"\nSaved: {out_path}")
    return out_path


def main():
    parser = argparse.ArgumentParser(
        description="Propaganda Machine — demonstrates how cherry-picked images create propaganda"
    )
    parser.add_argument("glorify", help="Country to glorify")
    parser.add_argument("denounce", help="Country to denounce")
    parser.add_argument(
        "--flip",
        action="store_true",
        help="Also generate the reverse to prove the point",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Custom output filename",
    )
    args = parser.parse_args()

    path1 = generate(args.glorify, args.denounce)

    if args.flip:
        print("\n" + "=" * 60)
        print("FLIPPING — now the other way around...")
        print("=" * 60)
        path2 = generate(args.denounce, args.glorify)
        print(f"\nBoth images saved. Compare them to see how easy this is:")
        print(f"  {path1}")
        print(f"  {path2}")
    else:
        print(f"\nTip: run with --flip to generate the reverse and see how any country can be targeted.")


if __name__ == "__main__":
    main()
