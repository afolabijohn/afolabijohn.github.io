"""Build the portfolio site (docs/) from the templates and each project's results.

    python update_data.py   # copy the projects' results/ into site_data/
    python build_site.py

No number is typed by hand into a page. Templates contain {{placeholders}};
this script fills them from site_data/, which holds unchanged copies of each
project's saved results. An unknown or unfilled placeholder stops the build.

The output folder is called docs/ because GitHub Pages can serve it directly.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
TEMPLATES, OUT, SITE_DATA = ROOT / "site_templates", ROOT / "docs", ROOT / "site_data"
RESULTS = SITE_DATA / "loan"  # from loan-tape-data-quality's results/
LOAN_EXPLAINER = RESULTS / "explainer.json"
RAIL_DATA = SITE_DATA / "rail"  # from rail-defect-localisation's results/
RAIL = RAIL_DATA / "benchmark_runs.csv"
RAIL_JUNCTIONS = RAIL_DATA / "junction_runs.csv"
RAIL_PREDICTIONS = RAIL_DATA / "junction_predictions.csv"
RAIL_EXPLAINER = RAIL_DATA / "explainer.json"
MORTGAGE = SITE_DATA / "mortgage"  # from mortgage-rate-rises' results/
AFFORD = SITE_DATA / "affordability"  # from house-price-affordability's results/
NEAR, HMM = "Nearest track", "HMM (Viterbi)"
RAIL_MAIN_NOISE = 8.0
PAGES = ["index.html", "loan-checker.html", "rail.html", "mortgage.html", "affordability.html", "style.css"]
OLD, NEW = "global_z_raw", "segment_robust_log"  # v1 (dissertation) and rule A01

PLAIN_NAMES = {  # error type -> (what a reader would call it, example)
    "value_in_thousands": ("Typed in thousands", "£250,000 entered as 250"),
    "value_missing_zero": ("A missing zero", "£250,000 entered as £25,000"),
    "value_extra_zero": ("An extra zero", "£250,000 entered as £2,500,000"),
    "value_placeholder": ("A dummy value", "a filler such as £9,999,999"),
    "value_digits_transposed": ("Two digits swapped", "£190,000 entered as £910,000"),
    "value_from_another_loan": ("Copied from another loan", "a real price on the wrong home"),
    "value_stale_original": ("An out-of-date value", "a price from years ago"),
}


def whole_pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def numbers() -> dict[str, str]:
    """Every figure quoted in the text, read from results/."""
    fp = pd.read_csv(RESULTS / "outliers_clean_false_positives.csv", index_col="method")
    recall = pd.read_csv(RESULTS / "outliers_conventional.csv", index_col="method")
    masking = pd.read_csv(RESULTS / "outliers_masking.csv", index_col="method")
    sweep = pd.read_csv(RESULTS / "band_w08_allowance_sweep.csv", index_col=0)
    head = pd.read_csv(RESULTS / "headline.csv")
    # The fairest test: error types frozen before the balance rule was redesigned,
    # on realistic ("drifted") balances. Held-out 1 is quoted too, as the weakest result.
    hard = head[(head.world == "drifted") & head["test set"].str.startswith("Held-out 3")].set_index("checker")
    weak = head[(head.world == "drifted") & head["test set"].str.startswith("Held-out 1")].set_index("checker")
    # The old balance rule's false alarm rate is only recorded in results.md.
    section = (RESULTS / "results.md").read_text().split("## Legacy W08 on clean drifted tapes")[1]
    legacy = float(re.search(r"\| 2% \| ([\d.]+)% \|", section).group(1))
    v1, v2 = hard.loc["v1"], hard.loc["v2, band W08"]
    return {
        "old_fp": f"{fp.loc[OLD, 'false positives']:,}",
        "new_fp": f"{fp.loc[NEW, 'false positives']:,}",
        "old_london": whole_pct(float(fp.loc[OLD, "share in London"].rstrip("%")) / 100),
        "old_recall": whole_pct(recall.loc[OLD, "recall"]),
        "new_recall": whole_pct(recall.loc[NEW, "recall"]),
        "old_fp_dirty": str(recall.loc[OLD, "false positives"]),
        "new_fp_dirty": str(recall.loc[NEW, "false positives"]),
        "old_recall_few": whole_pct(float(masking.loc[OLD].iloc[0].rstrip("%")) / 100),
        "old_recall_many": whole_pct(float(masking.loc[OLD].iloc[2].rstrip("%")) / 100),
        "new_recall_few": whole_pct(float(masking.loc[NEW].iloc[0].rstrip("%")) / 100),
        "new_recall_many": whole_pct(float(masking.loc[NEW].iloc[2].rstrip("%")) / 100),
        "hard_v1_recall": whole_pct(v1.recall), "hard_v2_recall": whole_pct(v2.recall),
        "weak_v2_recall": whole_pct(weak.loc["v2, band W08", "recall"]),
        "hard_v1_precision": whole_pct(v1.precision), "hard_v2_precision": whole_pct(v2.precision),
        "balance_old_fp": f"{legacy}%",
        "balance_new_fp": whole_pct(sweep.loc[7.5].iloc[0]),
    }


def error_bars() -> str:
    """One row per kind of mistake: share caught by the old and new method."""
    r = pd.read_csv(RESULTS / "outliers_conventional_by_type.csv", index_col="error_type")
    if set(r.index) != set(PLAIN_NAMES):
        raise ValueError("PLAIN_NAMES does not match the error types in results/")
    rows = []
    for key, (name, example) in PLAIN_NAMES.items():
        bars = "".join(
            f'<div class="bar {cls}"><span class="who">{label}</span><span class="track">'
            f'<i style="width:{r.loc[key, m] * 100:.1f}%"></i></span><b>{whole_pct(r.loc[key, m])}</b></div>'
            for m, cls, label in [(OLD, "old", "Old"), (NEW, "new", "New")])
        rows.append(f'<div class="kind"><div><strong>{name}</strong><small>{example}</small></div><div>{bars}</div></div>')
    return "\n".join(rows)


def region_bars() -> str:
    """Old method's false alarms on clean tapes, by region (home page chart)."""
    s = pd.read_csv(RESULTS / "outliers_clean_false_positives_by_region.csv", index_col=0)[OLD]
    s = s.sort_values(ascending=False)
    shown = s[s > 0]
    rows = [(k, int(v)) for k, v in shown.items()] + [(f"The other {len(s) - len(shown)} regions", 0)]
    return "\n".join(f'<div class="bar {"new" if k == "London" else "old"}"><span class="who">{k}</span>'
                     f'<span class="track"><i style="width:{v / s.max() * 100:.1f}%"></i></span><b>{v}</b></div>'
                     for k, v in rows)


def pair_bars(rows: list[tuple[str, float, float]]) -> str:
    """One row per item: a grey bar for nearest-track snapping, a coloured one for the layout model."""
    out = []
    for name, near, hmm in rows:
        bars = "".join(f'<div class="bar {cls}"><span class="who">{label}</span><span class="track">'
                       f'<i style="width:{v * 100:.1f}%"></i></span><b>{whole_pct(v)}</b></div>'
                       for v, cls, label in [(near, "old", "Nearest"), (hmm, "new", "Layout")])
        out.append(f'<div class="kind"><div><strong>{name}</strong></div><div>{bars}</div></div>')
    return "\n".join(out)


def rail_numbers() -> dict[str, str]:
    """Rail figures for the homepage and the rail page, from the real track study
    (and the synthetic benchmark for comparison)."""
    j = pd.read_csv(RAIL_JUNCTIONS)
    main = j[j.noise_m == RAIL_MAIN_NOISE]
    rate = main.groupby("method").correct_track_rate.mean()
    by_layout = main.pivot_table(index="junction", columns="method", values="correct_track_rate", aggfunc="mean")
    by_layout = by_layout.sort_values(HMM, ascending=False)
    if not (by_layout[HMM] > by_layout[NEAR]).all():
        raise ValueError("The rail page says the layout model was ahead at every station; that is no longer true")
    by_noise = j.pivot_table(index="noise_m", columns="method", values="correct_track_rate", aggfunc="mean")
    if not (by_noise[HMM].is_monotonic_decreasing and by_noise[NEAR].is_monotonic_decreasing):
        raise ValueError("The rail page says both methods get worse with noisier GPS; that is no longer true")
    syn = pd.read_csv(RAIL).groupby("method").correct_track_rate.mean()
    defects = main.groupby("method")[["defect_hits", "defect_total"]].sum()
    hmm_runs = main[main.method == HMM]
    hard = hmm_runs.loc[hmm_runs.correct_track_rate.idxmin()]
    homepage_bars = "\n".join(
        f'<div class="bar {cls}"><span class="who">{label}</span><span class="track">'
        f'<i style="width:{rate[m] * 100:.1f}%"></i></span><b>{whole_pct(rate[m])}</b></div>'
        for m, cls, label in [(NEAR, "old", "Nearest track"), (HMM, "new", "Track layout model")])
    n_layouts, per_layout = j.junction.nunique(), j.seed.nunique()
    return {
        "rail_near": whole_pct(rate[NEAR]), "rail_hmm": whole_pct(rate[HMM]),
        "rail_bars": homepage_bars, "rail_layouts": str(n_layouts), "rail_runs": str(per_layout),
        "rail_total_runs": str(len(hmm_runs)), "main_noise": f"{RAIL_MAIN_NOISE:g}",
        "rail_worst": whole_pct(hard.correct_track_rate), "rail_worst_layout": hard.junction,
        "layout_bars": pair_bars([(k, r[NEAR], r[HMM]) for k, r in by_layout.iterrows()]
                                 + [("Test network (made up)", syn[NEAR], syn[HMM])]),
        "noise_bars": pair_bars([(f"GPS {k:g} m off", r[NEAR], r[HMM]) for k, r in by_noise.iterrows()]),
        "defects_hmm": whole_pct(defects.loc[HMM, "defect_hits"] / defects.loc[HMM, "defect_total"]),
        "defects_near": whole_pct(defects.loc[NEAR, "defect_hits"] / defects.loc[NEAR, "defect_total"]),
        "defects_total": f"{defects.loc[HMM, 'defect_total']:,}",
    }


RAIL_PLAIN = {  # the prediction keys in rail_junction_predictions.csv, in plain English
    "hmm_beats_nearest": "The layout model would beat nearest-track snapping at every station.",
    "smaller_gain": "Its lead would be smaller than on my made-up test network.",
    "noise": "As GPS got worse, nearest-track snapping would fall off faster.",
    "defects": "It would put at least 90% of defects on the right track.",
}


def rail_predictions() -> str:
    p = pd.read_csv(RAIL_PREDICTIONS)
    if set(p.key) != set(RAIL_PLAIN):
        raise ValueError("RAIL_PLAIN does not match the predictions in site_data/rail/")
    return "\n".join(f'    <li><strong>{RAIL_PLAIN[r.key]}</strong> {"Held" if r.held else "Did not hold"}: '
                      f'{html.escape(r.evidence.replace("HMM", "layout model").replace(" layouts", " stations"))}.</li>' for r in p.itertuples())


def rail_page() -> dict[str, str]:
    n = rail_numbers()
    data = json.loads(RAIL_EXPLAINER.read_text())
    j = pd.read_csv(RAIL_JUNCTIONS)
    data["total"] = int(len(j[(j.noise_m == RAIL_MAIN_NOISE) & (j.method == HMM)]))
    data["perLayout"] = int(j.seed.nunique())
    shown = next(r["layout"] for r in data["runs"] if r["kind"] == "typical")
    return n | {
        "shown_layout": shown,
        "lead": f"Follow the shape of the railway. On real track around {n['rail_layouts']} UK stations, a model that "
                f"knows the layout put {n['rail_hmm']} of GPS positions on the right track. Snapping each one to the "
                f"nearest track managed {n['rail_near']}.",
        "layouts_title": "The layout model was ahead at every station",
        "noise_title": "Both get worse as GPS gets worse",
        "runs": n["rail_runs"],
        "predictions": rail_predictions(),
        "hard_sentence": f"In the hardest of the {n['rail_total_runs']} runs, at {n['rail_worst_layout']}, it put only "
                         f"{n['rail_worst']} of positions on the right track.",
        # "</" inside a script tag would end it early; JSON allows the escaped form.
        "explainer_json": json.dumps(data, separators=(",", ":")).replace("</", "<\\/"),
    }


MORTGAGE_PLAIN = {  # the prediction keys in mortgage/predictions.csv, in plain English
    "point_rise": "A 1 point rise would cost between £100 and £130 a month, at any starting rate from 1% to 6%.",
    "worst_2_year": "The worst rise off a 2-year fix would be more than £400 a month.",
    "worst_5_year_in_2026": "The worst rise off a 5-year fix would come in 2026.",
    "mostly_falls": "Coming off a 2-year fix would raise the payment in fewer than half of the months.",
    "five_worse_now": "Right now, people ending a 5-year fix would face a bigger rise than those ending a 2-year fix.",
}


def month_name(m: str) -> str:
    """'2023-08' -> 'August 2023'."""
    return pd.Period(m, freq="M").strftime("%B %Y")


def pct(x: float) -> str:
    return f"{x:.2f}%"


def mortgage_page() -> dict[str, str]:
    """Figures for the mortgage page and its homepage card, from the mortgage project's results."""
    data = json.loads((MORTGAGE / "explainer.json").read_text())
    costs = pd.read_csv(MORTGAGE / "point_rise_costs.csv")
    whole = costs[costs.rate.isin([1, 2, 3, 4, 5, 6])]
    s2, s5 = (pd.read_csv(MORTGAGE / f"shocks_{k}.csv", dtype={"month": str}) for k in ("2-year", "5-year"))
    w2, w5 = s2.loc[s2.change.idxmax()], s5.loc[s5.change.idxmax()]
    for s_ in (s2, s5):  # the shock chart's axis runs from -£400 to +£600
        if s_.change.min() < -400 or s_.change.max() > 600:
            raise ValueError("A remortgage shock is outside the chart's -£400 to +£600 axis")
    jump = pd.read_csv(MORTGAGE / "biggest_jumps.csv", dtype={"month": str}).iloc[0]
    peaks = pd.read_csv(MORTGAGE / "cycle_peaks.csv", dtype={"first_month_at_peak": str}).set_index("series")
    if not peaks.loc["fix2_75", "first_month_at_peak"] < peaks.loc["bank_rate", "first_month_at_peak"]:
        raise ValueError("The mortgage page says fixes peaked before Bank Rate; that is no longer true")
    if not jump["rise"] > jump["bank_rate_change"]:
        raise ValueError("The mortgage page says fixes jumped more than Bank Rate; that is no longer true")
    latest = s2.month.iloc[-1]
    p = pd.read_csv(MORTGAGE / "predictions.csv")
    if set(p.key) != set(MORTGAGE_PLAIN):
        raise ValueError("MORTGAGE_PLAIN does not match the predictions in site_data/mortgage/")
    four = whole.set_index("rate").loc[4.0]
    if not whole.extra.between(90, 130).all():
        raise ValueError("The mortgage page says a 1 point rise costs about £100 a month; that is no longer true")
    card = [
        ("A 1 point rise, 4% to 5%", four.extra),
        (f"Off a 2-year fix, {month_name(w2.month)}", w2.change),
        (f"Off a 5-year fix, {month_name(w5.month)}", w5.change),
    ]
    top = max(v for _, v in card)
    return {
        "loan": f"£{data['loan']:,}", "years": str(data["years"]),
        "point_low": f"£{whole.extra.min():,.0f}", "point_high": f"£{whole.extra.max():,.0f}",
        "point_4": f"£{four.extra:,.0f}",
        "worst2": f"£{w2.change:,.0f}", "worst2_month": month_name(w2.month),
        "worst2_old": pct(w2.old_rate), "worst2_new": pct(w2.new_rate),
        "worst5": f"£{w5.change:,.0f}", "worst5_month": month_name(w5.month),
        "rose2": f"{(s2.change > 0).mean():.0%}", "months2": f"{len(s2):,}",
        "jump": f"{jump['rise']:.2f}", "jump_bank": f"{jump['bank_rate_change']:.2f}",
        "jump_month": month_name(jump["month"]),
        "fix_peak_month": month_name(peaks.loc["fix2_75", "first_month_at_peak"]),
        "bank_peak_month": month_name(peaks.loc["bank_rate", "first_month_at_peak"]),
        "fix2_90_peak": pct(peaks.loc["fix2_90", "peak"]),
        "now_month": month_name(latest),
        "now2": f"£{s2.set_index('month').loc[latest, 'change']:,.0f}",
        "now5": f"£{s5.set_index('month').loc[latest, 'change']:,.0f}",
        "first_year": data["months"][0][:4],
        "first_month": month_name(data["months"][0]), "last_month": month_name(data["months"][-1]),
        "mortgage_predictions": "\n".join(f'    <li><strong>{MORTGAGE_PLAIN[r.key]}</strong> {"Held" if r.held else "Did not hold"}: '
                                 f'{html.escape(r.evidence)}.</li>' for r in p.itertuples()),
        "mortgage_bars": "\n".join(
            f'<div class="bar {"old" if i == 0 else "new"}"><span class="who">{name}</span><span class="track">'
            f'<i style="width:{v / top * 100:.1f}%"></i></span><b>£{v:,.0f}</b></div>' for i, (name, v) in enumerate(card)),
        "mortgage_json": json.dumps(data, separators=(",", ":")).replace("</", "<\\/"),
    }


AFFORD_PLAIN = {  # the prediction keys in affordability/predictions.csv, in plain English
    "everywhere_worse": "Homes would be less affordable in every area in 2025 than in 1997.",
    "london_top_ten": "At least 5 of the 10 biggest rises would be in London.",
    "north_east_least": "The North East would have the smallest rise of any region.",
    "gap_wider": "The gap between expensive and cheap areas would be wider.",
    "london_eased": "More than half of London would be more affordable than in 2015.",
    "london_biggest_falls": "At least 5 of the 10 biggest falls since 2021 would be in London.",
}


def plain_bars(rows: list[tuple[str, float]], coloured: set[int]) -> str:
    top = max(v for _, v in rows)
    return "\n".join(f'<div class="bar {"new" if i in coloured else "old"}"><span class="who">{html.escape(name)}</span><span class="track">'
                     f'<i style="width:{v / top * 100:.1f}%"></i></span><b>{v:.1f}</b></div>' for i, (name, v) in enumerate(rows))


def affordability_page() -> dict[str, str]:
    """Figures for the affordability page and its homepage card (all named h_...)."""
    s = json.loads((AFFORD / "summary.json").read_text())
    data = json.loads((AFFORD / "explainer.json").read_text())
    rises = pd.read_csv(AFFORD / "rises_1997_2025.csv")
    _, late, recent = pd.read_csv(AFFORD / "periods.csv").itertuples(index=False)
    checks = pd.read_csv(AFFORD / "robustness.csv").set_index("version")
    p = pd.read_csv(AFFORD / "predictions.csv")
    n = s["national"]  # rounded to 2 decimals by ONS; bars use the unrounded figures, as the page's charts do
    exact = {str(y): price / pay for y, price, pay in zip(data["years"], *data["national"])}
    grew = pd.DataFrame([(region, price[10] / pay[10] / (price[0] / pay[0])) for _, region, price, pay in data["areas"] if pay[0]],
                        columns=["region", "times"]).groupby("region").times.median()  # 1997 to 2007
    if set(p.key) != set(AFFORD_PLAIN):
        raise ValueError("AFFORD_PLAIN does not match the predictions in site_data/affordability/")
    start = {y: checks[checks.index.str.startswith(f"Start in {y}")].iloc[0] for y in (1999, 2003)}
    claims = {
        "every area got worse": (rises.times > 1).all(),
        "every region's middle area roughly doubled by 2007": len(grew) == 10 and grew.between(1.9, 2.3).all(),
        "the middle area has barely changed since 2007": abs(late.middle_times - 1) < .1,
        "the North East became more affordable since 2007": late.north_east_middle_times < 1,
        "starting in 1999 changes no prediction": (start[1999][p.key] == checks.iloc[0][p.key]).all(),
    }
    wrong = [claim for claim, true in claims.items() if not true]
    if wrong:
        raise ValueError(f"No longer true on the affordability page: {wrong}")
    first, last = rises.iloc[0], rises.iloc[-1]
    return {
        "h_1997": f"{n['1997']:.2f}", "h_2025": f"{n['2025']:.2f}",
        "h_share": whole_pct((n["2007"] - n["1997"]) / (n["2025"] - n["1997"])),
        "h_areas_now": str(len(data["areas"])), "h_total": str(s["areas_total"]), "h_missing": str(len(s["missing_1997"])),
        "h_top": first.area, "h_top_2003": start[2003].biggest_rise,
        "h_late": f"{late.middle_times:.2f}", "h_late_london": f"{late.london_middle_times:.2f}",
        "h_eased": f"{s['eased_since_2021']} of {s['compared_since_2021']}",
        "h_recent_price": whole_pct(recent.price_times - 1), "h_recent_pay": whole_pct(recent.earnings_times - 1),
        "h_national_bars": plain_bars([(y, exact[y]) for y in ("1997", "2007", "2021", "2025")], {3}),
        "h_card_bars": plain_bars([("England & Wales, 1997", exact["1997"]), ("England & Wales, 2007", exact["2007"]), ("England & Wales, 2025", exact["2025"]),
                                   (f"{first.area}, 2025", first.ratio_end), (f"{last.area}, 2025", last.ratio_end)], {2, 3, 4}),
        "h_predictions": "\n".join(f'    <li><strong>{AFFORD_PLAIN[r.key]}</strong> {"Held" if r.held else "Did not hold"}: '
                                   f'{html.escape(r.evidence)}.</li>' for r in p.itertuples()),
        "h_json": json.dumps(data, separators=(",", ":")).replace("</", "<\\/"),
    }


def render() -> dict[str, str]:
    data = json.loads(LOAN_EXPLAINER.read_text())
    if data["oldLow"] >= 0:
        raise ValueError("The page says the old method's lower limit is below £0; that is no longer true")
    parts = [numbers(), rail_page(), mortgage_page(), affordability_page()]
    shared = {k for i, a in enumerate(parts) for b in parts[i + 1:] for k in a.keys() & b.keys()}
    if shared:  # a later page's value would silently replace an earlier one's
        raise ValueError(f"Placeholder names used by more than one page: {sorted(shared)}")
    values = {k: v for part in parts for k, v in part.items()} | {
        "error_bars": error_bars(), "region_bars": region_bars(),
        "chart_json": json.dumps(data, separators=(",", ":")),
        # Changes whenever the stylesheet does, so browsers don't keep an old copy.
        "css_version": hashlib.sha256((TEMPLATES / "style.css").read_bytes()).hexdigest()[:8],
        # The animated scenes in the yellow headers.
        "header_numbers": (TEMPLATES / "header-numbers.html").read_text().strip(),
        "header_scene": (TEMPLATES / "header-scene.html").read_text(),
        "header_balloons": (TEMPLATES / "header-balloons.html").read_text(),
        "header_coaster": (TEMPLATES / "header-coaster.html").read_text(),
        "header_street": (TEMPLATES / "header-street.html").read_text(),
        "header_train": (TEMPLATES / "header-train.html").read_text().replace(
            "{{rail_stations}}", json.dumps(pd.read_csv(RAIL_JUNCTIONS).junction.unique().tolist())),
        "old_high": f"£{round(data['oldHigh'], -4):,}",
    }

    def fill(match: re.Match) -> str:
        return values[match.group(1)]  # KeyError = a placeholder nobody defined

    return {p: re.sub(r"\{\{(\w+)\}\}", fill, (TEMPLATES / p).read_text()) for p in PAGES}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, text in render().items():
        (OUT / name).write_text(text)
        print(f"Wrote docs/{name} ({len(text) / 1024:.0f} KB)")
