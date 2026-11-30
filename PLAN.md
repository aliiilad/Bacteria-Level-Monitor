# Working Plan — Oahu Water Quality Predictor

Working plan for the Congressional App Challenge entry. Project context lives in
[`CLAUDE.md`](./CLAUDE.md); this file tracks **what we're doing, who's doing it, and in what
order.** The model is done, and the app is live at <https://safebeachesoahu.streamlit.app>
with live weather, its test results, and a limits section. What's left is a few small fixes,
three new features (see "New features" below), rewriting the README, an "About the team"
section, and a 3-minute video.

**App first, model later (decided Oct 14).** Until the Oct 18 freeze we both work on the app,
on separate branches at the same time (see "Working in parallel" below). Model improvements
wait (see "Model later").

**Person A** owns the model and data. **Person B** owns the app. The same plan is also on a
shared tick list: <https://claude.ai/artifact/JPhJCuFypuYq3ujDb6uiAe> (private; the owner
invites the teammate as an Editor). Tick items there as you go, and update the boxes here at
the end of each week.

## Deadline
- **Our target: submit Friday, Oct 23, 2026.** That leaves the weekend as a buffer.
- **Hard deadline: Monday, Oct 26, 2026, 12:00pm ET = 6:00am HST.** In Hawaiʻi that's before
  school on Monday, so treat Sunday night as the real cutoff.
- **Video:** 3 minutes max. It must cover purpose, intended audience, tools and languages, and
  what the app does.
- **AI rule:** AI tools are allowed only if disclosed, and the technical work must be
  significantly our own. Most commits so far came from Claude sessions (28 of 46 on Sep 29).
  From Sep 29 on we write and commit our own changes, and each of us should be able to
  explain every line on camera.

## Current status (Sep 29)
- [x] BWTF Oahu data downloaded (report 44 export), cleaned and labeled. The pipeline also
      drops 11 double-entered samples.
- [x] 9 swim beaches picked, 2018 onward (see "Selected beaches" below).
- [x] Weather join: Open-Meteo daily weather per beach, antecedent-rain features.
- [x] Class notebook (`notebooks/U02_L050_LRProject.ipynb`): linear regression on
      log(enterococcus) by our own gradient descent. Runs top to bottom, and Part 4.4 saves
      `beaches.csv`.
- [x] App model: same method with only inputs the app can get live, tested on 2025–26,
      exported to `models/model.json` by `scripts/build_dataset.py` (Part 8), together with
      the flash-flood and beach-only comparison.
- [x] Processed data refreshed: `tide` column and duplicate cleanup are in. On Sep 29,
      re-running `python scripts/build_dataset.py` reproduced every committed CSV and
      `model.json` exactly.
- [x] Streamlit app "Safe Beaches Oʻahu" (called "Kai Check Oʻahu" in the CAC entry) (`ui/app.py`): live Open-Meteo weather, risk gauge, "why"
      bars, what-if sliders, map, "How well it works" chart (section 04), "Know the limits"
      cards, and a fallback when the weather fetch fails. Runs with no errors.
- [x] Deployed to a public URL: <https://safebeachesoahu.streamlit.app> (Oct 14).
- [ ] Small fixes: the Windows date bug, the deprecated Streamlit argument, and the misplaced
      comment are fixed; the Magic Island pin is left (week 1).
- [ ] New features: 3-day outlook, "What should I do?" with a safer-beach suggestion, and a
      shareable beach link (weeks 2–3). Email alerts are back on (Oct 16).
- [ ] README and CLAUDE.md still describe the old plan.
- [ ] "About the team" section.
- [ ] Video and submission.

## Where the model stands
The app model trains on 2018–2024 (976 samples) and is tested on 2025–26 samples it never saw
(293 samples, 89 unsafe). "Unsafe" = enterococcus > 130 MPN/100 mL.

| Approach | Unsafe caught (recall) | Flagged that were unsafe (precision) | AUC |
|---|--:|--:|--:|
| Flash-flood stand-in (≥ 25 mm rain that day) | 4% (4 of 89) | 57% (only 7 flagged) | – |
| Beach only, no weather, flags at 50% | 42% | 88% | 0.83 |
| App model, flags at 50% | 55% | 83% | 0.87 |
| **App model, flags at 30%** | **80%** | 63% | **0.87** |

All four rows come from Part 8 of `scripts/build_dataset.py` and are saved in
`models/model.json` under `test.comparison`. The app's section 04 draws its chart from there.

- **Video headline:** the model catches 80% of unsafe water; a flash-flood rule catches 4%.
- The flash-flood stand-in uses Open-Meteo rainfall, not real NWS warnings. Call it an
  approximation.
- The beach does most of the work: beach alone scores 0.83 AUC and weather adds about 0.05.
  The app says so in its limits section.

## How the app model works
Built by `scripts/build_dataset.py` (Part 8), saved in `models/model.json`, and scored by
`ui/risk_model.py`.

| Input | Column | Unit | Live source (Open-Meteo forecast API) |
|---|---|---|---|
| Beach | `site_id` | one of 9 sites | Picked in the app |
| 7-day rain | `rain_prev_7days` | mm, the 7 days before today | Sum of daily `rain_sum` |
| Days since rain | `days_since_rain` | days (rain < 1 mm counts as dry) | Count back through daily `rain_sum` |
| Temperature | `temp_mean` | °C, today's mean | `temperature_2m_mean` |
| Wind | `wind_max` | km/h, today's max | `wind_speed_10m_max` |

```
ŷ    = b + beach offset + Σ wᵢ · (xᵢ − meanᵢ) / spreadᵢ    predicted ln(1 + enterococcus)
risk = 1 − Φ((ln 131 − ŷ) / σ),  σ ≈ 1.42                  chance of more than 130 MPN/100 mL
```

- **Why no tide or same-day rain:** tide isn't in the forecast, and same-day rain includes rain
  after the 6–10am sample time. Dropping both didn't hurt test accuracy.
- **Bands in the app:** under 30% lower risk · 30–60% caution · over 60% likely unsafe.
- **Guard rails:** inputs are clamped to the training range and the displayed risk is capped
  at 99%. The app fetches weather at the same grid points the training data came from, and
  caches it for an hour.

## New features (decided Sep 30)
Three features that turn the gauge into a decision. All of them must be done by
**Sunday, Oct 18**; after that we only fix bugs and make the video. Owners were updated on
Oct 14 so we can build them at the same time (see "Working in parallel" below).

1. **3-day outlook** (Person A). A row under the gauge card: today plus the next 3 days,
   each with its risk % and color, e.g. "Tue 38% · Wed 36% · Thu 71%".
   - `ui/risk_model.py`: in `fetch_daily_weather`, change `forecast_days` from 1 to 4.
     Today is then the 4th entry from the end, not the last.
   - `ui/app.py`: `fetch_live_features` assumes the last entry is today, both for the date
     (`["time"][-1]`) and for the features. Cut the lists off at today so the gauge, map,
     and "why" bars stay on today.
   - For each of the 4 days, cut the daily lists off at that day and pass them to
     `features_from_daily` (it treats the last entry as "today"), then to `predict`.
   - Mark days 2–3 "less certain": forecast rain gets less reliable further out.
   - **Known catch:** rain enters the model only as a 7-day total, so after a storm the risk
     stays almost flat for a week, then drops all at once on day 8 (Magic Island – Bowls
     after 60 mm: 39%, 38%, … 34%, then 12%). The outlook will show rain *coming*, not the
     water clearing after 2–3 days. See the week 3 experiment.
2. **"What should I do?" + a safer beach** (Person B). Under the verdict:
   - 2–3 plain lines of advice for each band (lower risk / caution / likely unsafe). Take
     the health wording from the Hawaiʻi DOH Clean Water Branch site, not from an AI tool.
   - When the band is caution or likely unsafe, suggest the nearest beach that's lower risk
     today, e.g. "Kailua Beach Park · 12% · 14 km away". Use the same risk numbers as the
     map, and the haversine formula on the lat/lon in `beaches.csv` for straight-line
     distance. We have no driving times, so don't claim minutes.
   - The two Magic Island points are the same beach: never suggest one for the other.
     Define that rule once in `ui/recommend.py`; the map imports it to draw Magic Island as
     one pin, so Person B does the pin too.
   - If no beach is lower risk today, say so.
   - Put the logic (distance, safer-beach pick, advice per band) in a new plain-Python file,
     `ui/recommend.py`, with no Streamlit in it. `ui/app.py` only calls it and draws the
     result. See "App architecture and user data" below.
3. **Shareable beach link** (Person A since Oct 14). `?beach=kailua` opens the app on that
   beach.
   - Read `st.query_params` on load to pick the beach; update it when the beach changes.
   - Give each beach a short name for the link (a dict in `ui/app.py`).
   - One line under the picker: "Bookmark this page or add it to your Home Screen."
4. **Email alerts: back on (Oct 16), built by Person B.** Sign up with an email, a beach, and a
   level; get an email the morning that beach crosses your level, and one more when it's back to
   lower risk. Decided Oct 16:
   - **Sending:** a team Gmail with an app password (no website domain needed).
   - **Storing:** a free Supabase table, `scripts/alerts_schema.sql`: email, beach, level, a random
     token for the confirm and unsubscribe links, confirmed yes/no. Row-level security on.
   - **Level:** each person picks 30%+ (caution or worse) or 60%+ (likely unsafe).
   - **How often:** only when the beach crosses the level, then once when it drops back. No repeats.
   - **In each alert:** how long the 3-day outlook keeps it risky, and the 3 nearest lower-risk
     beaches, plus a link to the site.
   - **On the page:** its own "Track my beach" section after the map; the form starts with no beach
     picked.
   - Code: `ui/alerts.py` (no Streamlit), `scripts/send_alerts.py` (`--dry-run` prints instead of
     sending), `.github/workflows/alerts.yml` (5:30am HST daily, or "Run workflow").
   - **Setup only we can do:** the Gmail, the Supabase project, and the five secrets in Streamlit
     and GitHub. Steps: `docs/ALERTS_SETUP.md`. Until then the form says alerts are being set up.
5. **Model improvements** (e.g. logistic regression compared with the current linear
   regression): after the app features. See "Model later" below.

## Working in parallel (decided Oct 14)
App first, model later. From Oct 14 to the Oct 18 freeze we both build app features at the
same time, each on our own branch. Live app: <https://safebeachesoahu.streamlit.app>.

**Who does what**
- **Person A:** 3-day outlook, both halves (feature 1; it starts in `ui/risk_model.py`), the
  shareable beach link (feature 3), and the "About the team" section.
- **Person B:** "What should I do?" + safer beach (feature 2), Magic Island as one pin (same
  "one beach" rule as feature 2), and pinning `ui/requirements.txt`.

**Step 0: one setup commit on `main` before we split up.** One of us writes it, the other
pulls it. Without it, features 1 and 2 edit the same lines of the gauge card and git can't
merge them.
1. Two empty slots in the gauge card (`ui/app.py`, section 01), each under its own comment
   with a blank line between. Each person only changes the lines under their own comment:
   ```python
   # Feature 1 (Person A): 3-day outlook row.
   outlook_html = ""

   # Feature 2 (Person B): "What should I do?" + safer beach.
   advice_html = ""
   ...
   <div class="verdict" style="color:{color}">{verdict}</div>{advice_html}{outlook_html}
   ```
   The blank line matters: git can't merge two branches that change touching lines, so with
   the slots on back-to-back lines our two branches would conflict (tested Oct 14). Nobody
   needs to edit the `{advice_html}{outlook_html}` line.
2. Today's risk for every beach, worked out once right after `test = model["test"]`:
   ```python
   typical = risk_model.typical_features(model)
   today_risks = {str(s): risk_model.predict(model, s, live[str(s)] if live else typical)[0]
                  for s in beaches.site_id}
   ```
   Feature 2 needs these numbers in section 01, and the safer-beach pick must match the map.
   The map loop (section 03) reads from `today_risks` too, but keeps using `prob` for the
   selected beach so the "Try different weather" sliders still move its dot.
3. Three empty sections in `ui/style.css`, in different parts of the file: "01 · 3-day
   outlook" (after the gauge card styles), "01 · What should I do? + safer beach" (after the
   "why" bars), and "About the team" (after the footer).

Tested Oct 14 on a scratch copy: a Person A branch (outlook, link, About) and a Person B
branch (advice, `recommend.py`, Magic Island pin, requirements) merged into `main` with no
conflicts, in either order.

**What each piece touches** (`ui/app.py` unless noted)

| Work | Where | Overlaps with |
|---|---|---|
| 1. 3-day outlook | `fetch_daily_weather` in `ui/risk_model.py`, `fetch_live_features`, `outlook_html` | nothing after step 0 |
| 2. Advice + safer beach | new `ui/recommend.py`, `advice_html`, `today_risks` | Magic Island pin (same person) |
| 3. `?beach=` link | beach picker in section 01 + a short-name dict | nothing |
| Magic Island as one pin | map loop in section 03 | feature 2 (same person) |
| About the team | footer | nothing |
| Pin requirements | `ui/requirements.txt` | nothing |

**How we merge**
- One branch per feature, made from `main` after step 0.
- Before opening a PR: `git pull origin main`, then `streamlit run ui/app.py` and click
  through the page.
- Merge the smallest first (the beach link), then whatever is ready.
- CSS: put your styles in your own section of `ui/style.css` (added in step 0), including
  phone-width rules in their own `@media` block there, not in the shared "Phone widths"
  block. If git still shows a conflict, keep both sides.
- After each merge, check the live app: Streamlit Community Cloud redeploys from `main`.

## Model later (decided Oct 14)
The app keeps working through a model change as long as these three things stay the same:
- `predict(model, site_id, features)` in `ui/risk_model.py` still returns `(risk, pushes)`.
- `features_from_daily` still returns the same four inputs (`rain_prev_7days`,
  `days_since_rain`, `temp_mean`, `wind_max`).
- `models/model.json` still has the keys the app reads: `features` (with `min`/`max`),
  `site_offsets`, `weather_points`, `train_years`, `n_train`, and `test` (`years`, `n`,
  `n_unsafe`, `auc`, `flag_at_30`, `comparison`).

What that means for the candidates:
- **Logistic regression instead of linear regression:** can keep all three; only the inside
  of `predict` changes.
- **Week 3 rain experiment** (split `rain_prev_7days` in two): renames the inputs, so
  `INPUTS`, `FACTOR_LABELS`, and `weather_line` in `ui/app.py` change too, along with the
  input table in "How the app model works".

**When:** by the freeze rule, a model change lands either by Sun, Oct 18 (only if the app
features finish early) or after we submit. Not during video week: section 04 and the video's
"80% vs 4%" come from `model.json`, so a late model change means re-recording. Any model
change re-runs `python scripts/build_dataset.py` and updates the numbers in "Where the model
stands" and the README.

## App architecture and user data (decided Sep 30)
- **We stay on Streamlit.** Full stack (separate JavaScript front end, API server, and
  database) would mean rebuilding a working app in a new language before the Oct 18 freeze,
  with more of the code coming from AI. Judges score what the app does and how we explain it,
  not the framework. "Rigor" is our test results, and those don't depend on the stack.
- **Keep logic separate from display,** so a move to full stack later reuses the code:
  plain-Python files (`ui/risk_model.py`, `ui/recommend.py`) hold the model, distance,
  safer-beach, and advice logic; only `ui/app.py` imports Streamlit. A later FastAPI or Flask
  back end, or the email-alert job, imports the same files unchanged.
- **User data:** the app stores none. `beaches.csv` and `model.json` are app data, the same
  for everyone, in the repo. "Remember my beach" is the `?beach=` link: it survives a refresh,
  and bookmarking or sharing it is how people save or share a check. No accounts.
- **The only exception would be email alerts (feature 4, dropped for now):** email address +
  beach, nothing else, confirmed and unsubscribable. If we add them after submitting, say this
  plainly in the app and the README.
- **Full stack is only worth it** if we later need things Streamlit can't do, like accounts
  that follow a user across devices. Not before the CAC deadline.

## Week-by-week plan
Weeks run Monday to Sunday, Hawaiʻi time. Items already done on `main` are ticked.

### Week 1 · Sep 28 – Oct 4 · Fix the model and get a public URL
**Person A — model & data**
- [x] Drop `rain_same_day` and `tide` from the app model (`APP_FEATURES` in
      `scripts/build_dataset.py`).
- [x] Turn the prediction into a risk % (`ui/risk_model.py`).
- [x] Save `models/model.json` and print the 2025–26 test results (Part 8).
- [x] Re-run `python scripts/build_dataset.py` and commit `data/processed/`.
- [x] Add the flash-flood stand-in to Part 8's printout. Its precision moved from 67% to 57%
      after the duplicate cleanup; recall is still 4%.
- [x] Fix the comment on line 55 of `scripts/build_dataset.py`. The "time-based split"
      comment got glued onto the `FLASH_FLOOD_MM` line; it belongs on `TEST_FROM_YEAR`.

**Person B — app & product**
- [x] Streamlit app with map and gauge (`ui/app.py`), with `ui/requirements.txt`.
- [x] Pin exact versions in `ui/requirements.txt` (the ones that work on your laptop,
      from `pip freeze`), so the deployed app installs the same Streamlit you tested.
- [x] Replace `use_container_width=True` with `width="stretch"` in `ui/app.py` (line 313).
      Streamlit prints a warning that the old argument is being removed.
- [x] Fix the date on the gauge card (`ui/app.py` line 202): `strftime("%a %b %-d")` crashes
      on Windows. Build the day number with `.day` instead.
- [x] Deploy to Streamlit Community Cloud: share.streamlit.io → Create app → this repo,
      branch `main`, main file `ui/app.py`. Live at <https://safebeachesoahu.streamlit.app>.
- [ ] Check that live weather loads on the deployed app (the caption under the beach picker
      says "Today's forecast from Open-Meteo", not "Live weather is unavailable").
- [x] Show the two Magic Island sampling points as one pin. The pin follows the point the
      user picked, otherwise the higher risk of the two; its tooltip lists both.

**Together**
- [ ] Rewrite `README.md` and update `CLAUDE.md` to describe what we actually built. The
      README still says the app comes later, describes a gradient-boosting classifier, and
      has the old counts (1,267 samples, 29.9%). The Sep 28 edit removed the Congressional
      App Challenge line, so add a sentence back saying what this is for. Judges will read
      the repo.

### Week 2 · Oct 5 – 11 · Live weather in, real risk out
**Person A — model & data**
- [x] Fetch live weather from Open-Meteo (30 past days, one request for all beaches).
- [x] Build the four inputs the same way training did.
- [x] Clamp inputs to the training range and cap the displayed risk at 99%.
- [ ] Compare live forecast weather with the historical weather the model trained on, for a
      few recent days at 2–3 beaches. If rain totals differ a lot, add it to the app's limits.
- [x] 3-day outlook, forecast side: `forecast_days=4`, risk for each of the 4 days, and
      today still used for the gauge, map, and "why" bars (new feature 1).
- [x] 3-day outlook, app side: the row of 4 days under the gauge card, with days 2–3
      marked "less certain" (new feature 1).

**Person B — app & product**
- [x] Gauge with lower risk / caution / likely unsafe labels (30% / 60%).
- [x] "Why" bars for each factor, plus a biggest-factor sentence.
- [x] Each beach's track record ("X of Y samples over the limit"), which explains why
      Kahaluʻu (87%) almost always shows red.
- [x] "Try different weather" sliders, so we can demo a high-risk beach on a sunny day.
- [x] Limitations section: four "Know the limits" cards (beach does most of the work, few
      storm-day samples, stand-in baseline, not an official advisory). The footer's
      "Limitations" link now lands on it.
- [x] "What should I do?" advice for each band, worded from the DOH Clean Water Branch site
      (new feature 2). Text lives in `ADVICE` in `ui/recommend.py`.
- [x] "Try this beach instead": nearest lower-risk beach and its distance, with Magic Island
      counted as one beach (new feature 2). Only beaches under 30% count, and it's hidden in
      what-if mode and when live weather is down.

### Week 3 · Oct 12 – 18 · Polish the app and start the story
App first, model later: this week we both build app features (see "Working in parallel").

**Together**
- [x] Step 0, before splitting up: setup on `main` with the two gauge-card slots,
      `today_risks`, and the three CSS sections (see "Working in parallel"). Both of us pull
      `main` before starting.

**Person A — app features this week (model later)**
- [x] "How it works" chart, 80% versus 4%: done as section 04, "How well it works", with a
      "Show as table" option.
- 3-day outlook, both halves: the two week 2 items above (new feature 1).
- [ ] Shareable beach link: `?beach=...` opens that beach, plus the "add to Home Screen"
      line (new feature 3; moved from Person B on Oct 14).
- [ ] "About the team" section (moved from Person B on Oct 14). The nav's "About" and the
      footer's "About the team" links still land on the footer with nothing behind them. Add
      our names, school, and why we built it; the same text helps the CAC "inspiration"
      answer.
- [ ] Email the Surfrider Oʻahu BWTF coordinator. It helps the CAC "inspiration" answer.
- [ ] Later, see "Model later": in `scripts/build_dataset.py`, split `rain_prev_7days` into
      rain in the last 2 days and rain 3–7 days ago, then re-run Part 8. Keep it only if the
      2025–26 AUC and "caught at 30%" are at least as good. If kept, update
      `features_from_daily`, `INPUTS`, `FACTOR_LABELS`, and `weather_line` in `ui/app.py`,
      and the input table above, and commit `data/processed/` and `models/model.json`
      together. Either way, write down the result.

**Person B — app & product**
- "What should I do?" + safer beach: the two week 2 items above (new feature 2).
- Magic Island as one pin: the week 1 item above, using the same "one beach" rule as the
  safer-beach pick.
- Pin exact versions in `ui/requirements.txt`: the week 1 item above.
- [ ] Check the layout on a phone, on the live URL.
- [x] Clear message when the weather fetch fails (falls back to a typical day), and an
      hourly weather cache.
- [ ] README with screenshots, the live URL, and the AI disclosure.
- [x] Email alerts code (new feature 4, back on Oct 16): sign-up form, confirm/unsubscribe
      links, daily job. See feature 4 above.
- [ ] Email alerts setup: team Gmail + app password, Supabase table, five secrets in Streamlit
      and GitHub (`docs/ALERTS_SETUP.md`), then a dry run and one real test email.

**Together**
- [ ] Feature freeze Sunday, Oct 18: after that, bug fixes and the video only.

### Week 4 · Oct 19 – 23 · Record the video and submit on Friday
**Person A — model & data**
- [ ] Finish the video script, following the outline below.

**Person B — app & product**
- [ ] Record the video on the live app.

**Together**
- [ ] Submit on the CAC portal by Friday, Oct 23.

## Any time before the deadline
- [ ] Confirm our congressional district is taking part in 2026 (district map on
      congressionalappchallenge.us).
- [ ] Register both teammates on the CAC student portal.
- [ ] Keep a running log of what AI tools did, for the required disclosure. Commits by
      "Claude" in `git log` are part of that record.
- [ ] Make sure we can both explain every line of code on camera.

## Video outline (3:00 max)
| Time | Beat | What to show |
|---|---|---|
| 0:00 – 0:20 | Hook | Bacteria tests happen every two weeks. Rain happens any day. Most days, nobody knows if the water is safe. |
| 0:20 – 1:50 | Live demo | One real decision on a phone: "Going to Kailua on Saturday, is it OK?" Open the shared link, read the gauge, the 3-day outlook, and the "why" bars. Then show a red beach with its "What should I do?" advice and the safer beach it suggests (use "Try different weather" if the forecast is all dry). |
| 1:50 – 2:30 | How it works | Surfrider samples, Open-Meteo weather, our own gradient descent. Show section 04: 80% caught versus 4%. |
| 2:30 – 3:00 | Limits and tools | Biweekly sampling, a small dataset, not an official advisory. Name Python, pandas, Streamlit, and the AI tools we used. |

## Selected beaches (training scope)
**Decision:** train on **swimming beaches only** (excluding stream mouths, boat ramps, canals,
and sensor points, even though several of those are the biggest bacteria hotspots). The app
predicts *ocean swim safety*, so the training sites should be places people actually swim.
Filtered set lives in **`samples_beaches.csv`** (same schema as `samples.csv`).

- **Year range: 2018+.** Pre-2018 is sparse and gappy (~92 samples total across 2001–2016);
  2018 onward is ~180–560 samples/yr. Each site simply starts when its record starts.
- **9 sampling points across 7–8 popular beaches, all four regions**, chosen for sample count,
  coverage through 2025–2026 (so the time-split has recent test data), and a spread of risk
  levels so the single "site"-aware model has both safe and unsafe examples to learn from.
  Counts below match the committed `beaches.csv` (newer export, duplicates removed).

  | Beach (region) | n (2018+) | unsafe % |
  |---|---|---|
  | Kahaluʻu Beach (East) | 184 | 87% |
  | Magic Island / Ala Moana — Canoe Launch (South) | 168 | 40% |
  | Magic Island / Ala Moana — Bowls (South) | 165 | 18% |
  | Waialae Beach Park (South) | 146 | 27% |
  | Kaʻalāwai / Cromwell's (South) | 162 | 10% |
  | Pūpūkea tidepools / Shark's Cove (North) | 163 | 11% |
  | Kaiaka Bay (North) | 92 | 41% |
  | Kailua Beach Park (East) | 112 | 8% |
  | Pōkaʻi Bay – Inside (West) | 77 | 6% |

  **Totals: 1,269 samples, 382 unsafe (30.1%).**

- **Candidate additional swim beaches** (all excluded for now): Wailupe Beach Park (S,
  127/18%) and Pililāʻau (W, 46/13%) are the clean adds; South Kāneʻohe Bay + Kaimalino
  (Windward, ~25%) and Chocolates (N surf break, 66%) carry more signal but stretch the "swim
  beach" label.

- **Notes / honest limits:**
  - Magic Island Bowls + Canoe Launch are two sampling points at the *same* place (Ala Moana);
    keep both for signal, but present them as one beach on the app map.
  - Recent-year (2025–2026) unsafe counts are thin for the low-risk beaches (Cromwell's 2,
    Pūpūkea 2, Waialae 3, Kailua 4, Pōkaʻi 2), so test recall and AUC lean on the high-risk
    sites.
  - West side (Pōkaʻi) is the thinnest and lowest-risk; kept for island-wide map coverage.

- **Reference table:** `beaches.csv` — one row per selected beach (site_id, beach_name,
  region, full_site_name, lat/lon, n_samples, n_unsafe, unsafe_pct, first_year, last_year).
  The app reads it for the beach list, map, and track-record line.

## Shared files
Don't change a schema without telling the other person.

1. **`data/processed/samples.csv`** — one row per BWTF sample.
   `sample_id, site_id, site_name, latitude, longitude, date, datetime_utc,
   enterococcus, ent_modifier, tide, unsafe`
   `unsafe = 1` when enterococcus > 130 MPN/100 mL (Hawaii DOH). `date` is the local
   Honolulu collection date (join key); `datetime_utc` is the exact timestamp.
2. **`data/processed/samples_beaches_weather.csv`** — the 9-beach samples plus weather
   features: `rain_same_day, rain_prev_7days, days_since_rain, temp_mean, wind_max`.
   The app model uses only the last four.
3. **`data/processed/beaches.csv`** — one row per beach; read by the app. Its beach names
   come from the `BEACH_LABELS` list in `scripts/build_dataset.py` (same list as notebook
   Part 4.4), in the order the app's beach picker shows them.
4. **`models/model.json`** — the app model: intercept, beach offsets, feature weights and
   scaling, `residual_sd`, weather grid points, `n_train`, and 2025–26 test metrics including
   `test.comparison` (the four-row table above).

## Ground rules
- **No leakage.** Every weather feature uses only what was known at sample time. That's why
  the app model has no `rain_same_day`: it includes rain after the morning sample.
- **Time-based split, always.** Train on older years, test on 2025–26. No random shuffling.
- **Be honest about limits.** Biweekly sampling under-represents storm days, the dataset is
  small, and the beach itself explains most of the risk.
- **Disclose AI-tool use** (CAC rule); the code must be genuinely ours.
- **We commit our own work.** Pull before you start, run the app before you commit, push
  when done. If data or the model changes, re-run `python scripts/build_dataset.py` and commit
  `data/processed/` and `models/model.json` together.

## Sources
- [2026 CAC rules (PDF)](https://www.congressionalappchallenge.us/wp-content/uploads/2026/05/2026-CAC-Rules.pdf)
- [Congressional App Challenge](https://www.congressionalappchallenge.us/): district map and student portal
- [Surfrider Blue Water Task Force, Oʻahu report 44](https://bwtf.surfrider.org/report/44)
- [Open-Meteo forecast API docs](https://open-meteo.com/en/docs)
- [Streamlit Community Cloud: deploy an app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app)
