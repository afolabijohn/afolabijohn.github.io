"""Copy each project's saved results into site_data/, then rebuild with build_site.py.

    python update_data.py [--loan PATH] [--rail PATH] [--mortgage PATH] [--affordability PATH] [--waiting PATH]

The pages quote these files and nothing else, so every number on the site comes from
a project's own results/ folder. By default the projects are cloned next to this one.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
FILES = {
    # github.com/afolabijohn/loan-tape-data-quality: run_evaluation.py,
    # run_outlier_study.py and export_explainer.py write these.
    "loan": ["headline.csv", "results.md", "band_w08_allowance_sweep.csv",
             "outliers_clean_false_positives.csv", "outliers_clean_false_positives_by_region.csv",
             "outliers_conventional.csv", "outliers_conventional_by_type.csv",
             "outliers_masking.csv", "explainer.json"],
    # github.com/afolabijohn/rail-defect-localisation: benchmark.py,
    # junction_study.py and export_explainer.py write these.
    "rail": ["benchmark_runs.csv", "junction_runs.csv", "junction_predictions.csv", "explainer.json"],
    # github.com/afolabijohn/mortgage-rate-rises: run_analysis.py writes these.
    "mortgage": ["point_rise_costs.csv", "shocks_2-year.csv", "shocks_5-year.csv", "predictions.csv",
                 "biggest_jumps.csv", "cycle_peaks.csv", "explainer.json"],
    # github.com/afolabijohn/house-price-affordability: run_analysis.py writes these.
    "affordability": ["summary.json", "periods.csv", "rises_1997_2025.csv", "robustness.csv", "predictions.csv", "explainer.json"],
    # github.com/afolabijohn/nhs-waiting-times: run_analysis.py writes these.
    "waiting": ["summary.json", "areas.csv", "specialties.csv", "robustness.csv", "predictions.csv", "explainer.json"],
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--loan", type=Path, default=ROOT.parent / "loan-dq")
    parser.add_argument("--rail", type=Path, default=ROOT.parent / "rail-defect-localisation")
    parser.add_argument("--mortgage", type=Path, default=ROOT.parent / "mortgage-rates")
    parser.add_argument("--affordability", type=Path, default=ROOT.parent / "house-price-affordability")
    parser.add_argument("--waiting", type=Path, default=ROOT.parent / "nhs-waiting-times")
    args = parser.parse_args()
    for project, names in FILES.items():
        source = getattr(args, project) / "results"
        for name in names:
            shutil.copyfile(source / name, ROOT / "site_data" / project / name)
            print(f"Copied {source / name}")
