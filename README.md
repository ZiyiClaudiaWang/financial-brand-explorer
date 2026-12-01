# Financial Brand Explorer

An interactive dashboard for exploring how financial-services brand awareness, usage, and preference differ across generations

**[Open the interactive dashboard](https://ziyiclaudiawang.github.io/financial-brand-explorer/)**

## What you can explore

- **Brand leaderboard** — rank 30 brands by awareness, current use, most preferred, least preferred, or net preference; compare overall results or individual generations
- **Preference & usage map** — see how reported current use and most-preferred selections relate across brands
- **Brand comparison** — compare up to five brands across Gen Z, Millennials, Gen X, and Baby Boomers
- **Generational heatmap** — scan brand-by-generation differences and sort by metric or generational gap
- **Brand details** — view a brand's results, within-survey rank, and differences across generations
- **Key takeaways** — each chart has a short plain-language summary that updates with the selected filters
- **How to read this dashboard** — a short guide at the top that defines every measure and the main caveats

## Data & interpretation

The dashboard uses a **cleaned, unweighted survey sample of 982 respondents** across 30 financial-services brands and four generations

| Measure | Meaning |
| --- | --- |
| Awareness | Percentage who recognize the brand |
| Current use | Percentage who report currently using the brand |
| Most preferred | Percentage selecting the brand among their most-wanted brands |
| Least preferred | Percentage selecting the brand among their least-wanted brands |
| Net preference | Most preferred minus least preferred, in percentage points (pp) |

Results describe **this survey sample**, not population market shares or causal effects. Preference and usage are separate measures, not stages of a conversion funnel

## How the Key takeaways are generated

The takeaway text is **rule-based and precomputed** — no AI model or API is called when the page loads. `scripts/build_insights.py` reads `data/brand_metrics.json`, fills fixed sentence templates, and writes `data/insights.json` (185 entries covering the leaderboard, heatmap, preference & usage map and brand details). The brand comparison chart builds its sentences in the browser from the same data, because users can pick any combination of brands

| Rule | Detail |
| --- | --- |
| Generation gaps | Two-proportion z-test between a brand's highest and lowest generation, Holm-corrected across the 30 brands for each measure (α = 0.05). Only significant gaps are described as higher or lower |
| Comparisons within one audience | Two shares from the same respondents are not independent, so a gap is called "clear" only if it exceeds a conservative worst-case bound |
| Net preference | Described only; not tested for significance |
| Wording | Sentences describe the sample. The build fails if any number in a sentence does not come from the data, or if causal or market-share wording appears (e.g. "because", "drives", "market share") |

To regenerate the text after the data changes:

```bash
python scripts/build_insights.py
```

## Project files

- `index.html` — interactive, browser-based dashboard
- `data/brand_metrics.json` — aggregated brand-by-generation metrics
- `data/insights.json` — precomputed Key takeaways text, generated from the metrics
- `scripts/build_insights.py` — builds and validates `data/insights.json`
- `assets/logos/` — brand logos used in the dashboard

The dashboard is a static site published with **GitHub Pages**, with no backend or account required. Open the link above to explore it; updates to the published `main` branch are reflected on the site after deployment

To preview locally, serve the folder rather than opening `index.html` directly (browsers block the page from loading `data/insights.json` from a local file, so the Key takeaways boxes stay hidden):

```bash
python -m http.server 8000
# then open http://localhost:8000
```

## Status

**MVP · V9** — ready for team review. Further changes will be guided by feedback from the project team

*Developed as an academic research prototype in the Columbia University QMSS × Intuify practicum. This is not an official Intuify product. Brand names and logos belong to their respective owners.*
