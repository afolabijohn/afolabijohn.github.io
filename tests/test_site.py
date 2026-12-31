"""The portfolio pages must match the results they quote.

That the chart's limits agree with the real loan method is tested in the loan
project (tests/test_explainer.py), which can run that method.
"""
import json

import pandas as pd

import build_site


def test_docs_are_up_to_date():
    # Fails if results/ or a template changed and build_site.py was not re-run.
    for name, text in build_site.render().items():
        assert (build_site.OUT / name).read_text() == text, f"run build_site.py: docs/{name} is stale"


def test_headline_numbers():
    n = build_site.numbers()
    assert (n["old_recall"], n["new_recall"]) == ("19%", "64%")
    assert (n["old_fp"], n["new_fp"], n["old_london"]) == ("803", "77", "82%")
    assert (n["balance_old_fp"], n["balance_new_fp"]) == ("60.5%", "2%")


def test_rail_numbers():
    n = build_site.rail_numbers()
    assert (n["rail_near"], n["rail_hmm"], n["rail_total_runs"], n["rail_layouts"]) == ("45%", "79%", "120", "4")
    assert (n["rail_worst"], n["rail_worst_layout"]) == ("5%", "Derby")
    assert (n["defects_hmm"], n["defects_near"], n["defects_total"]) == ("81%", "47%", "1,198")
    assert "96%" in n["layout_bars"] and "60%" in n["layout_bars"]  # synthetic network, for comparison


def test_rail_animation_scores_match_the_study():
    runs = pd.read_csv(build_site.RAIL_JUNCTIONS)
    for r in json.loads(build_site.RAIL_EXPLAINER.read_text())["runs"]:
        row = runs[(runs.junction == r["layout"]) & (runs.seed == r["seed"]) & (runs.noise_m == r["noise"])]
        for key, method in [("hmm", build_site.HMM), ("near", build_site.NEAR)]:
            study = row[row.method == method].correct_track_rate.iloc[0]
            assert abs(study - r["rate"][key]) < 1e-3
            marks = [m[2] for m in r[key] if m]
            assert abs(sum(marks) / len(marks) - study) < 1e-3  # the page's running score ends here


def test_mortgage_numbers():
    n = build_site.mortgage_page()
    assert (n["loan"], n["years"], n["point_low"], n["point_high"], n["point_4"]) == ("£200,000", "25", "£94", "£125", "£114")
    assert (n["worst2"], n["worst2_month"], n["worst2_old"], n["worst2_new"]) == ("£491", "August 2023", "1.23%", "6.18%")
    assert (n["worst5"], n["worst5_month"], n["now5"], n["now2"]) == ("£326", "October 2026", "£308", "£84")
    assert (n["rose2"], n["months2"], n["jump"], n["jump_month"]) == ("31%", "359", "1.82", "October 2022")


def test_calculator_formula_matches_the_python_one():
    # The page's payment() must give the figures results/point_rise_costs.csv was computed with.
    import re
    import shutil
    import subprocess
    import pytest
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    js = re.search(r"function payment\(.*?\n\}", (build_site.TEMPLATES / "mortgage.html").read_text(), re.S).group(0)
    costs = pd.read_csv(build_site.MORTGAGE / "point_rise_costs.csv")
    rates = costs.rate.tolist()
    out = subprocess.run(["node", "-e", js + f"\nconsole.log(JSON.stringify({rates}.map(r => payment(200000, r, 25))))"],
                         capture_output=True, text=True, check=True).stdout
    for page, python in zip(json.loads(out), costs.payment):
        assert abs(page - python) < 0.01


def test_affordability_numbers():
    n = build_site.affordability_page()
    assert (n["h_1997"], n["h_2025"], n["h_share"], n["h_top"], n["h_top_2003"]) == ("3.55", "7.55", "90%", "Waltham Forest", "Burnley")
    assert (n["h_eased"], n["h_areas_now"], n["h_missing"], n["h_total"]) == ("298 of 317", "317", "29", "318")


def test_affordability_page_ranks_areas_like_the_python_analysis():
    import re
    import shutil
    import subprocess
    import pytest
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    page = (build_site.TEMPLATES / "affordability.html").read_text()
    js = "\n".join(re.search(rf"function {f}\(.*?\}}\n(?=function|\n)", page, re.S).group(0) for f in ("yearsOfPay", "timesBigger", "rises"))
    data = (build_site.AFFORD / "explainer.json").read_text()
    out = subprocess.run(["node", "-e", f"{js}\nconst D={data};console.log(JSON.stringify(rises(D.areas,0,28).map(([i,t])=>[D.areas[i][0],t])))"],
                         capture_output=True, text=True, check=True).stdout
    python = pd.read_csv(build_site.AFFORD / "rises_1997_2025.csv")
    result = json.loads(out)
    assert len(result) == len(python)
    for (name, times), row in zip(result, python.itertuples()):
        assert row.area.startswith(name) and abs(times - row.times) < 1e-4


def test_waiting_numbers():
    n = build_site.waiting_page()
    assert (n["w_middle_whole"], n["w_nine_whole"], n["w_areas"], n["w_area_gap"], n["w_specialty_gap"]) == ("10", "43", "106", "1.67", "3.00")
    assert (n["w_fast"], n["w_fast_wait"], n["w_slow"], n["w_slow_wait"]) == ("Newcastle Gateshead", "5.2", "North East Essex", "16.0")
    assert (n["w_within_18"], n["w_last_met"], n["w_slow_still"], n["w_slow_total"]) == ("66%", "February 2016", "26", "37")


def test_waiting_page_measures_the_gap_like_the_python_analysis():
    import re
    import shutil
    import subprocess
    import pytest
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    page = (build_site.TEMPLATES / "waiting.html").read_text()
    js = "\n".join(re.search(rf"^function {f}\(.*$", page, re.M).group(0) for f in ("quantile", "gap"))
    data = (build_site.WAITING / "explainer.json").read_text()
    out = subprocess.run(["node", "-e", f"{js}\nconst A={data}.areas;console.log(JSON.stringify([gap(A.map(a=>a.waits.all[1])),gap(A.map(a=>a.same))]))"],
                         capture_output=True, text=True, check=True).stdout
    summary = json.loads((build_site.WAITING / "summary.json").read_text())
    real, same = json.loads(out)
    assert abs(real - summary["area_gap"]) < 2e-3 and abs(same - summary["same_mix_gap"]) < 2e-3


def test_every_page_has_the_dark_mode_switch():
    for name, text in build_site.render().items():
        if name.endswith(".html"):
            assert text.count('id="theme"') == 1 and text.count("const theme = {") == 1, name
            assert text.index("const theme = {") < text.index("<body>"), f"{name}: must run before the page is drawn"
            charts = name != "index.html"  # the homepage has no chart that changes colour
            assert ("addEventListener('themechange', " in text) == charts, name


def test_number_shower_does_not_count_the_switch_as_words():
    # When it did, the pictures had no room left and shrank to a blob.
    assert "querySelectorAll('.in > :not(#theme), #still')" in build_site.render()["index.html"]
