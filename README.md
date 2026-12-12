# hugo-llms-txt

Generate [`llms.txt`](https://llmstxt.org/) from a Hugo content directory.

A hand-written `llms.txt` drifts from the site: it lists a page that was renamed, forgets the post published
last week, and keeps pointing at a section that no longer renders. This script generates the file from
`content/` on every build, so it can only list pages that exist.

## Usage

```bash
# generate static/llms.txt
python3 gen_llms.py --content content --base-url https://example.com --title "Example" \
    --description "One sentence about the site."

# print to stdout, write nothing (useful in CI as a diff check)
python3 gen_llms.py --content content --base-url https://example.com --check

# extra footer lines
python3 gen_llms.py --content content --base-url https://example.com \
    --note "Content is copyrighted: https://example.com/copyright/" \
    --note "Canonical form of each page has no tracking parameters."
```

Output shape:

```markdown
# Example

> One sentence about the site.

## Pages

- [Contact](https://example.com/contact/)

## Sections

- [Blog](https://example.com/blog/)

## Blog

- [Newest post](https://example.com/newest-post/)
- [Older post](https://example.com/older-post/)
```

## What it does and does not do

| Behaviour | Detail |
|---|---|
| Skips drafts | `draft: true` in front matter |
| Skips noindex pages | `noindex: true` |
| Skips unrendered sections | `build.render: never` (a section index with no page) |
| Canonical URLs | front matter `url` first, then `slug`, then the file name |
| Ordering | pages/sections alphabetically by path; groups with dates newest first |
| No invented text | no descriptions or licences that are not in the content; the `--description` and `--note` flags are yours to write |
| Front matter parser | a small line reader, not YAML — top-level scalars plus one nested key (`build.render`). Keep front matter to that shape or extend `front_matter()` |

Nothing is fetched from the network and nothing is written outside `--out`.

## Run it after a build

```bash
hugo --quiet --cleanDestinationDir -d public
python3 gen_llms.py --content content --base-url "$BASE_URL" --out public/llms.txt
```

If `static/llms.txt` is the source of truth for your build, write there before `hugo` instead — either way,
generate, do not maintain by hand.

## Tests

```bash
python3 -m unittest discover -s tests
```

Five fixture tests: nested front matter, URL precedence, draft/noindex/unrendered skipping, ordering, and the
rendered output.

## Why it exists

Extracted from a real site migration (WordPress with a Yoast-written `llms.txt` → static Hugo), where the
file silently went stale the day the CMS stopped writing it. No dependencies, Python 3.9+.

## Licence

GPL-3.0. See [LICENSE](LICENSE).
