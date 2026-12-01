"""Build precomputed "Key takeaways" text for the Financial Brand Explorer.

Reads   data/brand_metrics.json
Writes  data/insights.json

Every sentence is generated from rules and templates; no number is typed by hand
and no LLM is involved. Each entry stores the sentences together with the facts
they were built from, and `validate()` checks that every number in a sentence
appears in those facts and that no banned (causal / market-share) wording slips in.

Statistical rules
-----------------
* Differences BETWEEN generations (independent groups) use a two-proportion
  z-test. Within one metric, the 30 brand-level tests are Holm-corrected
  (family-wise alpha = 0.05). Only significant gaps are described as
  "higher" / "lower"; others are described as similar or left out.
* Comparisons WITHIN one audience (e.g. brand #1 vs brand #2, or a brand's use
  vs its most-preferred share) involve the same respondents, so the groups are
  not independent and we lack respondent-level data to estimate the covariance.
  We therefore use the worst-case (perfect negative correlation) variance bound:
      SE <= (sqrt(p1(1-p1)) + sqrt(p2(1-p2))) / sqrt(n)
  A gap is called "clear" only if it exceeds 1.96 x that bound. This is
  conservative: it may miss real gaps but should not overstate them.
* Net preference is a difference of two proportions with unknown covariance,
  so it is described only, never tested.

Usage:  python scripts/build_insights.py
"""

from __future__ import annotations

import json
import math
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_IN = ROOT / "data" / "brand_metrics.json"
DATA_OUT = ROOT / "data" / "insights.json"

GENS = ["Gen Z", "Millennials", "Gen X", "Baby Boomers"]
AUDIENCES = ["Overall"] + GENS
YOUNGER, OLDER = {"Gen Z", "Millennials"}, {"Gen X", "Baby Boomers"}
METRICS = {
    "awareness": "awareness",
    "use": "current use",
    "most": "most-preferred share",
    "least": "least-preferred share",
    "net": "net preference",
}
TESTABLE = {"awareness", "use", "most", "least"}  # net is descriptive only
N_FIELD = {"awareness": "awareness_n", "use": "use_n", "most": "preference_n", "least": "preference_n"}
ALPHA = 0.05
Z_CRIT = 1.96

BANNED = [
    r"\bbecause\b", r"\bdrives?\b", r"\bdriven\b", r"\bcauses?\b", r"\bconverts?\b",
    r"\bconversion\b", r"\bfunnel\b", r"\bmarket share\b", r"\bAmericans\b", r"\bconsumers\b",
]


# --------------------------------------------------------------------------- helpers
def fmt(v: float, metric: str) -> str:
    """Match the dashboard's own formatting: one decimal, % or pp."""
    return f"{v:.1f} pp" if metric == "net" else f"{v:.1f}%"


def possessive(name: str) -> str:
    return name + ("'" if name.endswith("s") else "'s")


def pp(v: float) -> str:
    return f"{abs(v):.1f} pp"


def join_names(names: list[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def ordinal_rank(r: int) -> str:
    return f"#{r}"


def norm_sf(z: float) -> float:
    """Upper-tail probability of the standard normal."""
    return 0.5 * math.erfc(z / math.sqrt(2))


def two_prop_p(p1: float, n1: int, p2: float, n2: int) -> float:
    """Two-sided p-value, pooled two-proportion z-test. p1, p2 in [0, 1]."""
    pooled = (p1 * n1 + p2 * n2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    return 2 * norm_sf(abs(p1 - p2) / se)


def clear_within_sample(p1: float, p2: float, n: int) -> bool:
    """Conservative check for two shares measured on the same respondents."""
    se = (math.sqrt(p1 * (1 - p1)) + math.sqrt(p2 * (1 - p2))) / math.sqrt(n)
    return abs(p1 - p2) > Z_CRIT * se


def holm(pvals: dict[str, float], alpha: float = ALPHA) -> dict[str, bool]:
    """Holm step-down: returns {key: significant}."""
    ordered = sorted(pvals.items(), key=lambda kv: kv[1])
    m, out, still = len(ordered), {}, True
    for i, (k, p) in enumerate(ordered):
        still = still and p <= alpha / (m - i)
        out[k] = still
    return out


# --------------------------------------------------------------------------- data
def load():
    rows = json.loads(DATA_IN.read_text())
    idx = {(r["brand"], r["generation"]): r for r in rows}
    brands = sorted({r["brand"] for r in rows})
    return idx, brands


def ranking(idx, brands, metric, audience):
    """Brands sorted high -> low on metric for one audience."""
    return sorted(brands, key=lambda b: idx[(b, audience)][metric], reverse=True)


def generation_gaps(idx, brands, metric):
    """Per brand: highest and lowest generation, gap, and Holm-corrected significance."""
    gaps, pvals = {}, {}
    for b in brands:
        vals = {g: idx[(b, g)][metric] for g in GENS}
        hi = max(vals, key=vals.get)
        lo = min(vals, key=vals.get)
        gaps[b] = {"high_gen": hi, "high": vals[hi], "low_gen": lo, "low": vals[lo],
                   "gap": vals[hi] - vals[lo]}
        if metric in TESTABLE:
            nf = N_FIELD[metric]
            pvals[b] = two_prop_p(vals[hi] / 100, idx[(b, hi)][nf], vals[lo] / 100, idx[(b, lo)][nf])
    sig = holm(pvals) if pvals else {}
    for b in brands:
        gaps[b]["significant"] = sig.get(b)  # None for net (not tested)
        gaps[b]["p"] = pvals.get(b)
    return gaps


def skew(g) -> str | None:
    if g["high_gen"] in YOUNGER and g["low_gen"] in OLDER:
        return "younger"
    if g["high_gen"] in OLDER and g["low_gen"] in YOUNGER:
        return "older"
    return None


# --------------------------------------------------------------------------- insight builders
def leaderboard(idx, brands, metric, audience):
    order = ranking(idx, brands, metric, audience)
    overall = ranking(idx, brands, metric, "Overall")
    v = lambda b: idx[(b, audience)][metric]
    top3 = order[:3]
    who = "all respondents" if audience == "Overall" else audience
    facts = {b: v(b) for b in top3}

    if metric == "least":
        lead = f"Among {who}, {join_names(top3)} are most often named as least preferred"
    elif metric == "net":
        lead = f"Among {who}, {join_names(top3)} have the highest net preference"
    else:
        lead = f"Among {who}, {join_names(top3)} rank highest on {METRICS[metric]}"
    sentences = [lead + " (" + ", ".join(fmt(v(b), metric) for b in top3) + ")."]

    # Is #1 clearly ahead of #2?  (same respondents -> conservative bound)
    a, b2 = order[0], order[1]
    gap = v(a) - v(b2)
    facts["lead_gap"] = round(gap, 1)
    if metric in TESTABLE and clear_within_sample(v(a) / 100, v(b2) / 100, idx[(a, audience)]["n"]):
        sentences.append(f"{a} is clearly ahead of {b2}, by {pp(gap)}.")
    elif metric in TESTABLE:
        sentences.append(f"The gap between {a} and {b2} ({pp(gap)}) is small for this sample size.")

    # Biggest rank mover vs Overall
    if audience != "Overall":
        moves = {x: overall.index(x) - order.index(x) for x in brands}  # +: higher here than overall
        mover = max(moves, key=lambda x: abs(moves[x]))
        if abs(moves[mover]) >= 5:
            r_here, r_all = order.index(mover) + 1, overall.index(mover) + 1
            facts["mover_rank_here"], facts["mover_rank_overall"] = r_here, r_all
            sentences.append(f"{mover} ranks {ordinal_rank(r_here)} among {audience}, "
                             f"compared with {ordinal_rank(r_all)} overall.")
    return sentences, facts


def scatter(idx, brands, audience):
    """Brands whose most-preferred share differs most from their current-use share."""
    who = "all respondents" if audience == "Overall" else audience
    n = idx[(brands[0], audience)]["n"]
    diffs = {b: idx[(b, audience)]["most"] - idx[(b, audience)]["use"] for b in brands}
    clear = {b: d for b, d in diffs.items()
             if clear_within_sample(idx[(b, audience)]["most"] / 100, idx[(b, audience)]["use"] / 100, n)}
    above = sorted((b for b in clear if clear[b] > 0), key=lambda b: -clear[b])[:2]
    below = sorted((b for b in clear if clear[b] < 0), key=lambda b: clear[b])[:2]
    sentences, facts = [], {}
    for b in above + below:
        facts[b] = {"most": idx[(b, audience)]["most"], "use": idx[(b, audience)]["use"]}
    if above:
        parts = [f"{b} ({fmt(facts[b]['most'], 'most')} vs {fmt(facts[b]['use'], 'use')})" for b in above]
        sentences.append(f"Among {who}, more respondents chose {join_names(parts)} as most preferred "
                         f"than report currently using them.")
    if below:
        parts = [f"{b} ({fmt(facts[b]['use'], 'use')} vs {fmt(facts[b]['most'], 'most')})" for b in below]
        lead = join_names(parts) if above else f"Among {who}, {join_names(parts)}"
        sentences.append(f"{lead} are currently used by more respondents than choose them "
                         f"as most preferred.")
    if not sentences:
        sentences.append(f"Among {who}, no brand's most-preferred share differs clearly from its "
                         f"current-use share at this sample size.")
    return sentences, facts


def heatmap(idx, brands, metric, gaps):
    ranked = sorted(brands, key=lambda b: -gaps[b]["gap"])
    facts, sentences = {}, []
    if metric in TESTABLE:
        sig = [b for b in ranked if gaps[b]["significant"]]
        facts["n_significant"] = len(sig)
        top = sig[:3]
        if top:
            for b in top:
                facts[b] = round(gaps[b]["gap"], 1)
            detail = join_names([f"{b} ({pp(gaps[b]['gap'])})" for b in top])
            sentences.append(f"The widest generational gaps in {METRICS[metric]} are for {detail}.")
            skews = {skew(gaps[b]) for b in top}
            if skews == {"younger"}:
                sentences.append("All three are higher among younger respondents (Gen Z or Millennials).")
            elif skews == {"older"}:
                sentences.append("All three are higher among older respondents (Gen X or Baby Boomers).")
            sentences.append(f"{len(sig)} of 30 brands show a statistically significant gap between "
                             f"their highest and lowest generation.")
        else:
            sentences.append(f"No brand shows a statistically significant generational gap in "
                             f"{METRICS[metric]}.")
    else:
        top = ranked[:3]
        for b in top:
            facts[b] = round(gaps[b]["gap"], 1)
        detail = join_names([f"{b} ({pp(gaps[b]['gap'])})" for b in top])
        sentences.append(f"The widest generational spreads in net preference are for {detail}. "
                         f"Net preference is shown descriptively and not tested for significance.")
    return sentences, facts


def brand_detail(idx, brands, brand, metric, gaps, ranks):
    g = gaps[metric][brand]
    facts = {"high": g["high"], "low": g["low"], "gap": round(g["gap"], 1),
             "high_gen": g["high_gen"], "low_gen": g["low_gen"], "significant": g["significant"]}
    label = METRICS[metric]
    base = (f"{possessive(brand)} {label} is highest among {g['high_gen']} ({fmt(g['high'], metric)}) "
            f"and lowest among {g['low_gen']} ({fmt(g['low'], metric)})")
    if g["significant"] is True:
        sentences = [base + f", a statistically significant gap of {pp(g['gap'])}."]
    elif g["significant"] is False:
        sentences = [base + f"; the {pp(g['gap'])} gap is within what sampling variation could produce."]
    else:
        sentences = [base + f", a spread of {pp(g['gap'])} (not tested)."]

    # Cross-metric contrast: awareness rank vs most-preferred rank (Overall)
    ra, rm = ranks["awareness"][brand], ranks["most"][brand]
    facts["rank_awareness"], facts["rank_most"] = ra, rm
    if rm - ra >= 10:
        sentences.append(f"Overall, it is widely recognized ({ordinal_rank(ra)} on awareness) but less often "
                         f"chosen as most preferred ({ordinal_rank(rm)}).")
    elif ra - rm >= 10:
        sentences.append(f"Overall, it is chosen as most preferred more often ({ordinal_rank(rm)}) than its "
                         f"awareness rank ({ordinal_rank(ra)}) would suggest.")
    return sentences, facts


# --------------------------------------------------------------------------- validation
NUM_RE = re.compile(r"#?\d+(?:\.\d+)?")


def flatten_numbers(obj) -> set[str]:
    out = set()
    if isinstance(obj, dict):
        for v in obj.values():
            out |= flatten_numbers(v)
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        out |= {f"{obj:.1f}", f"{abs(obj):.1f}", str(int(obj)) if float(obj).is_integer() else ""}
    return out - {""}


ALLOWED_CONSTANTS = {"30", "#1"}  # "30 brands"


def validate(insights: dict) -> list[str]:
    problems = []
    for key, entry in insights.items():
        allowed = flatten_numbers(entry["facts"]) | ALLOWED_CONSTANTS
        for s in entry["sentences"]:
            for tok in NUM_RE.findall(s):
                if tok.lstrip("#") not in allowed and tok not in allowed:
                    problems.append(f"{key}: number {tok!r} not in facts -> {s}")
            for pat in BANNED:
                if re.search(pat, s, flags=re.I):
                    problems.append(f"{key}: banned wording {pat!r} -> {s}")
    return problems


# --------------------------------------------------------------------------- main
def build():
    idx, brands = load()
    gaps = {m: generation_gaps(idx, brands, m) for m in METRICS}
    ranks = {m: {b: i + 1 for i, b in enumerate(ranking(idx, brands, m, "Overall"))} for m in METRICS}

    insights = {}
    for m in METRICS:
        for a in AUDIENCES:
            s, f = leaderboard(idx, brands, m, a)
            insights[f"leaderboard|{m}|{a}"] = {"sentences": s, "facts": f}
        s, f = heatmap(idx, brands, m, gaps[m])
        insights[f"heatmap|{m}"] = {"sentences": s, "facts": f}
        for b in brands:
            s, f = brand_detail(idx, brands, b, m, gaps, ranks)
            insights[f"brand|{b}|{m}"] = {"sentences": s, "facts": f}
    for a in AUDIENCES:
        s, f = scatter(idx, brands, a)
        insights[f"scatter|{a}"] = {"sentences": s, "facts": f}

    problems = validate(insights)
    if problems:
        raise SystemExit("Validation failed:\n" + "\n".join(problems))

    out = {
        "meta": {
            "generated": date.today().isoformat(),
            "source": "data/brand_metrics.json",
            "method": ("Rule-based templates. Generation gaps: two-proportion z-test, Holm-corrected "
                       "across 30 brands per metric, alpha 0.05. Within-audience comparisons: "
                       "conservative worst-case variance bound. Net preference: descriptive only."),
            "caveat": "Describes this unweighted survey sample (n = 982); not market share or causal effects.",
            "count": len(insights),
        },
        "insights": insights,
    }
    DATA_OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {len(insights)} insight entries to {DATA_OUT.relative_to(ROOT)}; validation passed.")


if __name__ == "__main__":
    build()
