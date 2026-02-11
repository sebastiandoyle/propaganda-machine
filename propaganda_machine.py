#!/usr/bin/env python3
"""
Propaganda Machine - An educational tool demonstrating how easily
cherry-picked imagery and framing can manufacture convincing
propaganda against ANY country.

Usage:
    python propaganda_machine.py "Japan" "USA"
    python propaganda_machine.py "Brazil" "UK" --swap
    python propaganda_machine.py "Nigeria" "France" --output my_output.jpg
"""

import argparse
import json
import os
import sys
import textwrap
from io import BytesIO

import requests
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont

load_dotenv()


def get_openai_client():
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        print("Error: OPENAI_API_KEY not set. Add it to .env or export it.")
        sys.exit(1)
    return OpenAI(api_key=key)


def generate_propaganda_text(client, country_glorify, country_denounce):
    """Use GPT to generate the propaganda framing for both countries."""
    prompt = f"""You are helping demonstrate how propaganda works for an educational project.

Compare {country_glorify} and {country_denounce}, creating propaganda-style messaging.

For {country_glorify} (the one being glorified):
- A short, powerful headline emphasizing greatness, heritage, or superiority (max 10 words)
- A search query for finding beautiful/impressive real photos (landscapes, culture, architecture, achievements)

For {country_denounce} (the one being attacked):
- A short, provocative headline highlighting failures, problems, or decline (max 10 words)
- A search query for finding negative real photos (poverty, pollution, decay, social issues)

Respond ONLY with this JSON:
{{
    "glorify": {{
        "headline": "...",
        "search_query": "..."
    }},
    "denounce": {{
        "headline": "...",
        "search_query": "..."
    }}
}}

Make headlines punchy and emotionally charged - the kind you'd see on a biased social media post.
Search queries should find REAL documentary-style photographs, not stock photos."""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )

    result = json.loads(response.choices[0].message.content)
    print(f"\n  Glorify: {result['glorify']['headline']}")
    print(f"  Search:  {result['glorify']['search_query']}")
    print(f"  Denounce: {result['denounce']['headline']}")
    print(f"  Search:   {result['denounce']['search_query']}")
    return result


def fetch_pexels_images(query, api_key, count=3):
    """Fetch images from Pexels API (free, reliable, legal)."""
    headers = {"Authorization": api_key}
    params = {"query": query, "per_page": count * 2, "orientation": "landscape"}
    resp = requests.get(
        "https://api.pexels.com/v1/search", headers=headers, params=params, timeout=15
    )

    if resp.status_code != 200:
        print(f"  Pexels API error: {resp.status_code}")
        return []

    data = resp.json()
    images = []
    for photo in data.get("photos", [])[:count]:
        url = photo["src"]["large"]
        try:
            img_resp = requests.get(url, timeout=15)
            img = Image.open(BytesIO(img_resp.content)).convert("RGB")
            images.append(img)
            print(f"  Downloaded: {photo['src']['large'][:80]}...")
        except Exception as e:
            print(f"  Failed to download image: {e}")

    return images


def create_placeholder_images(label, count=3, positive=True):
    """Generate colored placeholder images when no API key is available."""
    images = []
    if positive:
        colors = [(34, 139, 34), (0, 105, 148), (184, 134, 11)]
    else:
        colors = [(139, 0, 0), (105, 105, 105), (85, 85, 85)]

    for i in range(count):
        img = Image.new("RGB", (800, 500), colors[i % len(colors)])
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
        except OSError:
            font = ImageFont.load_default()
        text = f"[{label} image {i+1}]"
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            ((800 - tw) // 2, (500 - th) // 2), text, font=font, fill="white"
        )
        images.append(img)
    return images


def fetch_images(query, pexels_key, count=3, label=""):
    """Fetch images from Pexels, falling back to placeholders."""
    if pexels_key:
        images = fetch_pexels_images(query, pexels_key, count)
        if images:
            return images
        print("  Pexels returned no results, using placeholders.")
    else:
        print("  No PEXELS_API_KEY set, using placeholder images.")

    return create_placeholder_images(label, count, positive=("beautiful" in query.lower() or "culture" in query.lower()))


def compose_image(glorify_data, denounce_data, glorify_imgs, denounce_imgs, country_g, country_d):
    """Compose the final propaganda image in the X/Twitter post format."""
    W = 1200
    PAD = 40
    BG = (15, 15, 15)

    # Load fonts
    try:
        font_headline = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 36)
        font_country = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
        font_watermark = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
    except OSError:
        font_headline = ImageFont.load_default()
        font_country = font_headline
        font_watermark = font_headline

    # Image dimensions
    img_w = (W - PAD * 2 - 20 * 2) // 3
    img_h = int(img_w * 0.65)

    def section_height(headline):
        wrapped = textwrap.fill(headline, width=50)
        lines = wrapped.count("\n") + 1
        return 40 + lines * 42 + 20 + img_h + 30

    # Calculate total height dynamically
    h_top = section_height(glorify_data["headline"])
    h_bot = section_height(denounce_data["headline"])
    H = PAD + h_top + 20 + h_bot + 40  # top pad + section1 + divider gap + section2 + watermark

    canvas = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(canvas)

    def draw_section(y_start, headline, country, images, color):
        """Draw one country section (headline + 3 images)."""
        draw.text((PAD, y_start), country.upper(), font=font_country, fill=color)

        wrapped = textwrap.fill(headline, width=50)
        draw.text((PAD, y_start + 40), wrapped, font=font_headline, fill="white")

        lines = wrapped.count("\n") + 1
        img_y = y_start + 40 + lines * 42 + 20

        for i, img in enumerate(images[:3]):
            target_ratio = img_w / img_h
            src_ratio = img.width / img.height
            if src_ratio > target_ratio:
                new_w = int(img.height * target_ratio)
                left = (img.width - new_w) // 2
                img = img.crop((left, 0, left + new_w, img.height))
            else:
                new_h = int(img.width / target_ratio)
                top = (img.height - new_h) // 2
                img = img.crop((0, top, img.width, top + new_h))

            img = img.resize((img_w, img_h), Image.Resampling.LANCZOS)
            x = PAD + i * (img_w + 20)
            canvas.paste(img, (x, img_y))

        return img_y + img_h + 20

    # Top section: glorified country (green accent)
    mid = draw_section(PAD, glorify_data["headline"], country_g, glorify_imgs, (100, 220, 100))

    # Divider line
    draw.line([(PAD, mid), (W - PAD, mid)], fill=(60, 60, 60), width=2)

    # Bottom section: denounced country (red accent)
    draw_section(mid + 20, denounce_data["headline"], country_d, denounce_imgs, (220, 80, 80))

    # Watermark
    wm = "PROPAGANDA MACHINE - This image was auto-generated to demonstrate media manipulation"
    bbox = draw.textbbox((0, 0), wm, font=font_watermark)
    wm_w = bbox[2] - bbox[0]
    draw.text(((W - wm_w) // 2, H - 30), wm, font=font_watermark, fill=(80, 80, 80))

    return canvas


def main():
    parser = argparse.ArgumentParser(
        description="Generate propaganda-style comparison images to demonstrate media manipulation.",
        epilog="Example: python propaganda_machine.py Japan USA",
    )
    parser.add_argument("country_a", help="First country")
    parser.add_argument("country_b", help="Second country")
    parser.add_argument(
        "--swap",
        action="store_true",
        help="Swap which country is glorified vs denounced",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Output filename (default: output/<A>_vs_<B>.jpg)",
    )
    parser.add_argument(
        "--both",
        action="store_true",
        help="Generate BOTH versions (A glorified + B glorified) to prove the point",
    )
    args = parser.parse_args()

    if args.swap:
        glorify, denounce = args.country_b, args.country_a
    else:
        glorify, denounce = args.country_a, args.country_b

    pairs = [(glorify, denounce)]
    if args.both:
        pairs.append((denounce, glorify))

    client = get_openai_client()
    pexels_key = os.getenv("PEXELS_API_KEY")

    for g, d in pairs:
        print(f"\n{'='*60}")
        print(f"Generating: {g} (glorified) vs {d} (denounced)")
        print(f"{'='*60}")

        print("\n[1/3] Generating propaganda text...")
        text = generate_propaganda_text(client, g, d)

        print("\n[2/3] Fetching images...")
        print(f"  Searching positive images for {g}...")
        g_imgs = fetch_images(text["glorify"]["search_query"], pexels_key, 3, g)
        print(f"  Searching negative images for {d}...")
        d_imgs = fetch_images(text["denounce"]["search_query"], pexels_key, 3, d)

        print("\n[3/3] Composing image...")
        canvas = compose_image(text["glorify"], text["denounce"], g_imgs, d_imgs, g, d)

        if args.output and len(pairs) == 1:
            out_path = args.output
        else:
            os.makedirs("output", exist_ok=True)
            out_path = f"output/{g}_vs_{d}.jpg"

        canvas.save(out_path, quality=95)
        print(f"\n  Saved: {out_path}")

    if args.both:
        print(f"\n{'='*60}")
        print("Both versions generated. Compare them side by side to see")
        print("how the SAME two countries can be made to look completely")
        print("different depending on which one you choose to glorify.")
        print(f"{'='*60}")


if __name__ == "__main__":
    main()
