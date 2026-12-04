# em-ready: a daily high-risk practice site

A personal website of drills for rare, high-risk EM procedures and pathology. Each morning the
home page shows **Today's drill**; a coverage scheduler guarantees every topic returns on its tier
interval. Case drills are tap-to-reveal with self-rating, a streak and a coverage view. Each Sunday
a GitHub issue lists new candidate items from sources you have approved. There is no email or
WhatsApp: you open the site.

## How it fits together
- `topics.yaml`  your library
- `sources.yaml` source registry. Only `status: approved` sources are pulled; `proposed` ones wait for your OK.
- `scheduler.py` picks the topic (tier-based spacing, domain rotation, rating boost)
- `today.py`     picks today's topic, records it in `state.json`, writes `today.json`
- `build_site.py`, `app.js`, `drillparse.py` build the pages (`docs/`)
- `intake.py`    weekly pull of approved feeds/PubMed into a review checklist
- `content/`     the teaching content; topics without a file show "content pending"
- `.github/workflows/` `pages.yml` (daily pick + publish), `weekly.yml` (intake), `rate.yml` (ratings)

## Setup (about 10 minutes, once)
1. **GitHub.** Create a repository and upload this folder, including the `.github` folder.
   **GitHub Pages needs a public repository on a free account** (private works only on a paid
   plan, and the published site is still public). Everything in the repo is then readable,
   including `state.json` and the drafted content. There are no secrets to add.
2. Settings > Pages > Source: **GitHub Actions**.
3. Settings > Actions > General > Workflow permissions: **Read and write**.
4. Actions > publish-site > Run workflow. When it finishes, the site is at
   `https://<your-username>.github.io/<repo>/`. Bookmark it or add it to your phone's home screen.
5. It then refreshes itself every morning at about 06:30 Rome time (GitHub can be several minutes late).
6. Run `python intake.py --check-feeds` once; feed URLs are unverified and it reports any that fail.

## Using it
Case drills show one question at a time: tap Show answer, then Got it / Partly / Missed. Results,
the streak and your shaky list are stored **in your browser on that device only**. To make a rating
change the schedule, tap "Send to the schedule" on the result: it opens a prefilled GitHub issue; tap
Submit and `rate.yml` records it in `state.json` (only issues from the repo owner are accepted).

## Content and review
Pages marked "Draft for physician review" are written from approved sources only, paraphrased,
with a gaps section where the sources did not specify something. Edit the `.md` files freely.
They are study aids; confirm against the primary guideline and your local protocols.

## Commands
- `python today.py --dry-run`  preview the pick without recording it
- `python scheduler.py coverage`  last-drilled date and count per topic
- `python scheduler.py rate <topic-id> shaky|missed|nailed`  pull a topic forward
- `python build_site.py`  build `docs/` locally
