# Social Media Post Performance Analyzer

## Problem and Dataset Source
(Describe the problem: club/brand pages need data-backed content ideas.
Dataset: synthetic `data/social_posts.csv` created by `generate_data.py`, 140 rows.)

## AI Workflow and Prompts
1. Pandas cleans the data and computes engagement score, best day, best hour and top 10 posts.
2. Pandas computes caption pattern stats (length, hashtags, questions).
3. Only the stats and top 10 captions are sent to Groq (never the whole CSV).
4. The AI returns 5 ideas as JSON. Python validates the keys, platform, post type,
   best_time (must equal the pandas slot), and originality.

All prompts are in `prompts/prompts.md`.

## Model Used
openai/gpt-oss-20b via Groq API

## Test Results
(Paste the summary from `test-log.md`: X of 10 passed.)

## Improvement and Re-test
(Describe the ONE prompt change, the re-test, and honestly whether it helped.)

## Responsible AI Checks
- Captions that copy existing posts word-for-word are rejected.
- Hashtags are checked against a sensitive-terms list.
- Only synthetic data is used; no keys are committed.

## Live App Link
(Streamlit Community Cloud URL)

## Run locally
1. `pip install -r requirements.txt`
2. `python generate_data.py`
3. Create `.streamlit/secrets.toml` with `GROQ_API_KEY = "your_real_key"` (or copy `.env.example` to `.env`).
4. `streamlit run app.py` and tick "Use sample data".
