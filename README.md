# Propaganda Machine

A tool that generates propaganda-style country comparison images — the kind that flood X/Twitter every day — to prove a point: **they work on any country, in any direction, and they're designed to manipulate you.**

## The Story

I kept seeing posts on X with this format:

> **[Country A]: The Land of Innovation and Beauty**
> *[3 stunning cherry-picked photos]*
>
> **[Country B]: A Nation in Decline**
> *[3 depressing cherry-picked photos]*

And I believed them. Every single time. Japan vs USA. Scandinavia vs UK. Singapore vs India. Each one felt like an irrefutable argument backed by photographic evidence.

Then I noticed the pattern. The format was always the same:
- Glorify one country with its best moments
- Attack another with its worst moments
- Let the contrast do the emotional heavy lifting

The trick is that **you can do this with literally any two countries**. You can make Australia look like paradise and Japan look like hell. Then flip it. Both versions are equally convincing. Every country has beautiful landscapes and ugly problems. Every nation has cultural achievements and social failures.

The format works because:
1. **Cherry-picking** — 3 photos is enough to create a narrative, not enough to be representative
2. **Framing** — A provocative headline primes how you interpret the images
3. **Contrast** — Placing beauty next to ugliness creates a false binary
4. **Authority of photography** — "The camera doesn't lie" (but the curator does)

So I built this. Feed it any two countries and it generates a convincing propaganda image in seconds. Run it with `--both` and it generates **both directions** — proving that the entire format is a manipulation tool, not information.

## Usage

```bash
# Basic: glorify Japan, denounce USA
python propaganda_machine.py "Japan" "USA"

# Swap direction: glorify USA, denounce Japan
python propaganda_machine.py "Japan" "USA" --swap

# Generate BOTH directions to prove the point
python propaganda_machine.py "Japan" "USA" --both

# Custom output path
python propaganda_machine.py "Brazil" "UK" -o comparison.jpg
```

## Setup

```bash
# Clone
git clone https://github.com/sebastiandoyle/propaganda-machine.git
cd propaganda-machine

# Install
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env with your keys:
#   OPENAI_API_KEY - Required (for generating headlines)
#   PEXELS_API_KEY - Optional (for real photos; uses placeholders without it)
```

Get a free Pexels API key at [pexels.com/api](https://www.pexels.com/api/).

## How It Works

1. **GPT generates the framing** — Given two countries, it produces emotionally charged headlines and image search queries. It knows exactly what angles to take because this pattern is so common in its training data.
2. **Pexels provides the photos** — Real, high-quality photographs sourced by the AI-generated search queries. No deepfakes, no AI images. Just real photos, strategically selected.
3. **Pillow composes the image** — Dark background, bold headlines, 3-image grid for each country. The same layout you see on X every day.

## The Point

This isn't a tool for creating propaganda. It's a tool for **inoculating yourself against it.**

When you see that every country can be made to look amazing or terrible with the same template, the format loses its power over you. That's the goal.

The next time you see one of these posts on X and feel your emotions spike — remember that someone (or something) chose those 3 photos out of millions, wrote that headline to trigger exactly this reaction, and formatted it to look like objective comparison.

It's not information. It's design.

## Example

```bash
python propaganda_machine.py "Nigeria" "France" --both
```

This generates two images:
- `output/Nigeria_vs_France.jpg` — Nigeria glorified, France denounced
- `output/France_vs_Nigeria.jpg` — France glorified, Nigeria denounced

Both look equally convincing. That's the whole point.

## License

MIT
