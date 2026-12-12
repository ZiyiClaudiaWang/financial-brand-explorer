# Financial Brand Explorer

An interactive dashboard for exploring how financial-services brand awareness, usage, and preference differ across generations

**[Open the interactive dashboard](https://ziyiclaudiawang.github.io/financial-brand-explorer/)**

## What you can explore

- **What stands out** — top and bottom three brands for the selected audience and metric, plus the largest absolute Gen Z − Baby Boomers gap with its sign; ranking shortcuts open the full leaderboard.


- **Brand leaderboard** — rank 30 brands by awareness, current use, most preferred, least preferred, or net preference; compare overall results or individual generations, or rank by the signed Gen Z − Baby Boomers gap
- **Preference & usage map** — see how reported current use and most-preferred selections relate across brands
- **Brand comparison** — compare up to five brands across Gen Z, Millennials, Gen X, and Baby Boomers
- **Generational heatmap** — scan brand-by-generation differences using a single teal color scale; select a metric, sort brands, and view the signed Gen Z − Baby Boomers gap (pp; + = higher among Gen Z, − = higher among Baby Boomers)
- **Brand details** — view a brand's results, within-survey rank, and differences across generations
- **Key takeaways** — each chart has a short plain-language summary that updates with the selected filters
- **How to read this dashboard** — a compact, collapsed-by-default guide defining the measures and interpretation caveats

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

## Key takeaways

Each chart shows one short descriptive insight calculated in the browser from the displayed brand metrics. Summaries follow the selected metric, audience, ranking mode and comparison brands where applicable. No statistical tests or AI API are used.

## Project files

- `index.html` — interactive, browser-based dashboard
- `data/brand_metrics.json` — aggregated brand-by-generation metrics
- `assets/logos/` — brand logos used in the dashboard

The dashboard is a static site published with **GitHub Pages**, with no backend or account required. Open the link above to explore it; updates to the published `main` branch are reflected on the site after deployment


```bash
python -m http.server 8000
# then open http://localhost:8000
```

## Status

**Final dashboard version · December 2026** — feature-complete supporting deliverable for the Intuify practicum. The final presentation remains the primary deliverable.

### Final updates

- Restored What stands out for final delivery and aligned its gap summary with the signed Gen Z − Baby Boomers comparison. The header links to the original independent Action Card site.

- Removed the redundant brand-detail takeaway; simplified the heatmap gap column to plain numbers and improved contrast on dark heatmap tiles.


- Integrated the insights and readability improvements from PR #1, with one concise descriptive takeaway per chart.
- Removed statistical significance tests and the pre-generated insights pipeline; summaries now use the existing aggregated metrics directly.
- Preserved the original single-color heatmap palette and added a generational gap column.
- Retained grouped comparison bars for up to five brands and the preference–usage reference line.
- Improved spacing between the heatmap takeaway and the table.

The dashboard is intended for descriptive exploration and presentation support, not formal statistical inference. Final browser acceptance and client feedback are not recorded here.

*Developed as an academic research prototype in the Columbia University QMSS × Intuify practicum. This is not an official Intuify product. Brand names and logos belong to their respective owners.*
