# Propaganda Machine

A media-literacy tool that generates propaganda-style country comparison images — the kind that flood X/Twitter every day — to prove a point: **they work on any country, in any direction, and they're designed to manipulate you.**

## The Story

I kept seeing posts on X with this format:

> **[Country A]: The Land of Innovation and Beauty**
> *[6 stunning cherry-picked photos]*
>
> **[Country B]: A Nation in Decline**
> *[6 depressing cherry-picked photos]*

And I believed them. Every single time. Japan vs USA. Scandinavia vs UK. Singapore vs India. Each one felt like an irrefutable argument backed by photographic evidence.

Then I noticed the pattern. The format was always the same:
- Glorify one country with its best moments
- Attack another with its worst moments
- Let the contrast do the emotional heavy lifting

The trick is that **you can do this with literally any two countries**. You can make Australia look like paradise and Japan look like hell. Then flip it. Both versions are equally convincing. Every country has beautiful landscapes and ugly problems. Every nation has cultural achievements and social failures.

The format works because:
1. **Cherry-picking** — a handful of photos is enough to create a narrative, not enough to be representative
2. **Framing** — a provocative headline primes how you interpret the images
3. **Contrast** — placing beauty next to ugliness creates a false binary
4. **Authority of photography** — "the camera doesn't lie" (but the curator does)

So I built this. Feed it any two countries and it generates a convincing propaganda image in seconds. Run it with `--flip` and it generates **both directions** — proving that the entire format is a manipulation tool, not information.

## Usage

```bash
# Install
pip install -r requirements.txt

# Set your OpenAI API key
export OPENAI_API_KEY="your-key-here"

# Generate: glorify Japan, denounce USA
python propaganda_machine.py "Japan" "USA"

# Generate BOTH directions to prove the point
python propaganda_machine.py "Japan" "USA" --flip
```

Output images are saved to `output/`.

## The `--flip` Flag

This is the whole point of the project. When you run with `--flip`, the tool generates **two** images:

1. **Japan glorified, USA denounced**
2. **USA glorified, Japan denounced**

Both are equally convincing. Both use real photographs. Both *feel* true. And that's exactly the problem — the format is designed to bypass critical thinking regardless of which direction you point it.

## How It Works

1. **GPT generates the framing** — given two countries, it produces emotionally charged headlines and image search queries
2. **Bing Image Search** pulls real photographs matching those queries (no API key needed)
3. **The tool composites them** into a dark-mode poster with green/red accent bars — the same aesthetic you see on X every day

The whole thing takes about 30 seconds. That's how cheap propaganda is to produce.

## Why This Matters

These posts are not harmless memes. They are a template for manufacturing nationalist sentiment, xenophobia, and division at scale. The format works because:

- **Real photos** lend credibility (no AI-generated images needed)
- **Cherry-picking** is invisible — you don't see what was left out
- **The comparison structure** implies causation where none exists
- **Emotional framing** (headlines, colour, layout) overrides analysis
- **Volume** — the same template can target any audience, any country, any narrative

Next time you see one of these posts, ask yourself: could I make the same image in the other direction? The answer is always yes. And this tool proves it.

## Requirements

- Python 3.10+
- OpenAI API key (uses `gpt-4o-mini` — cheap and fast)
- Internet connection (for image search)

## License

MIT — use it to teach people how propaganda works.
