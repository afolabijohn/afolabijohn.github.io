# John Afolabi Oluwafisayo: data projects

**Live site: [afolabijohn.github.io](https://afolabijohn.github.io/)**

Each project starts with a question anyone might ask, answers it in a sentence, and then shows how I got there and what the answer can't tell you.

| Page | Question | Code |
|---|---|---|
| [Loan checker](https://afolabijohn.github.io/loan-checker.html) | How do you spot a typo in a house price? | [loan-tape-data-quality](https://github.com/afolabijohn/loan-tape-data-quality), [live app](https://loan-tape-checker.streamlit.app) |
| [Rail defects](https://afolabijohn.github.io/rail.html) | Which track is the rail defect on? | [rail-defect-localisation](https://github.com/afolabijohn/rail-defect-localisation) |
| [Mortgage rates](https://afolabijohn.github.io/mortgage.html) | What does a 1% rate rise do to a monthly mortgage payment? | [mortgage-rate-rises](https://github.com/afolabijohn/mortgage-rate-rises) |
| [Affordability](https://afolabijohn.github.io/affordability.html) | Where have homes become less affordable? | [house-price-affordability](https://github.com/afolabijohn/house-price-affordability) |
| [NHS waiting times](https://afolabijohn.github.io/waiting.html) | How long will I really wait for NHS treatment? | [nhs-waiting-times](https://github.com/afolabijohn/nhs-waiting-times) |

## How the site is built

No number is typed into a page by hand. Each project saves its results, and this repository turns them into pages.

```bash
python update_data.py   # copy each project's results/ into site_data/
python build_site.py    # fill the templates in site_templates/ and write docs/
python -m pytest -q     # check docs/ is up to date and the pages quote the results correctly
```

| Path | What it holds |
|---|---|
| `site_templates/` | The pages, with `{{placeholders}}` where numbers go |
| `site_data/loan/`, `site_data/rail/`, `site_data/mortgage/`, `site_data/affordability/`, `site_data/waiting/` | Unchanged copies of each project's results |
| `docs/` | The built site, served by GitHub Pages |

The pages are plain HTML, CSS and JavaScript, with no framework, and they work in light and dark mode: they follow the visitor's device unless the switch at the top is used. Track layouts on the rail page are © OpenStreetMap contributors, under the Open Database Licence. The mortgage page uses Bank of England data, the affordability page uses Office for National Statistics data and the waiting page uses NHS England data: all contain public sector information licensed under the Open Government Licence v3.0.
