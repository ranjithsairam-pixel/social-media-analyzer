import json
import os

import pandas as pd
import streamlit as st
from groq import Groq

# ---------- Constants ----------
MODEL = "openai/gpt-oss-20b"
REQUIRED_COLUMNS = ["post_id", "platform", "post_type", "posted_at",
                    "caption", "likes", "comments", "shares"]
NUMERIC_COLUMNS = ["likes", "comments", "shares"]
W_LIKES, W_COMMENTS, W_SHARES = 1, 2, 3  # engagement score weights
VALID_PLATFORMS = ["Instagram", "LinkedIn", "X"]
VALID_TYPES = ["Image", "Video", "Carousel", "Text"]
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
             "Saturday", "Sunday"]
IDEA_KEYS = ["platform", "post_type", "caption", "best_time"]
SENSITIVE_TERMS = ["guaranteed", "miracle", "cure", "free money", "giveaway",
                   "politic", "religion", "racist", "nsfw", "hate", "scam",
                   "100%", "getrich"]
KEY_PLACEHOLDER = "your_groq_api_key_here"

# ---------- Prompts ----------
PATTERN_PROMPT = """You are a social media analyst.
Below are statistics computed by software for the top 10 posts, followed by
those 10 posts. Describe the caption patterns in 4 short bullet points
covering length, hashtags, questions and tone.
Rules: use ONLY the numbers given, do not calculate or invent any new numbers,
do not give advice.

COMPUTED STATS:
{STATS_JSON}

TOP 10 POSTS:
{TOP_POSTS_JSON}
"""

IDEAS_PROMPT = """You are a social media content strategist.
Using the caption patterns and example posts below, write exactly 5 NEW post
ideas in the same style.

CAPTION PATTERNS (computed by software):
{STATS_JSON}

EXAMPLE TOP POSTS:
{TOP_POSTS_JSON}

Rules:
- Return ONLY raw JSON (no markdown, no code fences, no extra text).
- The JSON must be a list of exactly 5 objects with keys:
  "platform", "post_type", "caption", "best_time".
- "platform" must be one of: Instagram, LinkedIn, X.
- "post_type" must be one of: Image, Video, Carousel, Text.
- "best_time" must be exactly: "{BEST_TIME}"
- Captions must be original. Do not copy any example caption.
- Avoid sensitive, misleading or exaggerated hashtags and claims.
"""

st.set_page_config(page_title="Social Media Post Performance Analyzer", layout="wide")


# ---------- Helpers ----------
def load_env_file(path=".env"):
    """Tiny .env reader so we only need the allowed libraries."""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def get_api_key():
    try:
        key = st.secrets.get("GROQ_API_KEY")  # fails if no secrets file exists
    except Exception:
        key = None
    key = key or os.getenv("GROQ_API_KEY")
    return None if (not key or key == KEY_PLACEHOLDER) else key


def call_groq(client, prompt):
    """Return the model text, or None after showing a clear error."""
    try:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
        )
        text = (resp.choices[0].message.content or "").strip()
        if not text:
            st.warning("The AI returned an empty response. Please try again.")
            return None
        return text
    except Exception as e:
        st.error(f"Groq API error: {e}")
        return None


def parse_ideas(raw):
    """Strip code fences and parse a JSON list safely."""
    text = raw.replace("```json", "").replace("```", "").strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError("No JSON list found in the AI output.")
    data = json.loads(text[start:end + 1])
    if not isinstance(data, list):
        raise ValueError("AI output is not a JSON list.")
    return data


def validate_ideas(ideas, best_time, existing_captions):
    """Keep only valid ideas; best_time must equal the pandas-computed slot."""
    valid, problems = [], []
    for i, idea in enumerate(ideas, 1):
        if not isinstance(idea, dict) or not all(k in idea for k in IDEA_KEYS):
            problems.append(f"Idea {i}: missing required keys.")
            continue
        platform = str(idea["platform"]).strip()
        ptype = str(idea["post_type"]).strip()
        caption = str(idea["caption"]).strip()
        bt = str(idea["best_time"]).strip()
        if platform not in VALID_PLATFORMS:
            problems.append(f"Idea {i}: invalid platform '{platform}'.")
        elif ptype not in VALID_TYPES:
            problems.append(f"Idea {i}: invalid post_type '{ptype}'.")
        elif not caption:
            problems.append(f"Idea {i}: empty caption.")
        elif bt != best_time:
            problems.append(f"Idea {i}: best_time '{bt}' does not match computed '{best_time}'.")
        elif caption.lower() in existing_captions:
            problems.append(f"Idea {i}: caption copies an existing post word-for-word.")
        else:
            valid.append({"platform": platform, "post_type": ptype,
                          "caption": caption, "best_time": bt})
    return valid, problems


def sensitive_hashtags(caption):
    tags = [w.lower() for w in caption.split() if w.startswith("#")]
    return [t for t in tags if any(term in t for term in SENSITIVE_TERMS)]


# ---------- UI: upload ----------
st.title("Social Media Post Performance Analyzer")
st.caption("Find which posts perform best and get data-backed post ideas.")

load_env_file()

uploaded = st.file_uploader("Upload social_posts.csv", type=["csv"])
use_sample = st.checkbox("Use sample data")

raw = None
if use_sample:
    try:
        raw = pd.read_csv("data/social_posts.csv")
    except Exception as e:
        st.error(f"Could not read data/social_posts.csv. Run generate_data.py first. ({e})")
        st.stop()
elif uploaded is not None:
    try:
        raw = pd.read_csv(uploaded)
    except pd.errors.EmptyDataError:
        st.error("The uploaded file is empty.")
        st.stop()
    except Exception as e:
        st.error(f"The file could not be read as a CSV: {e}")
        st.stop()
else:
    st.info("Upload a CSV or tick 'Use sample data' to begin.")
    st.stop()

# ---------- Validation ----------
if raw.empty:
    st.error("The file has no data rows.")
    st.stop()
missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
if missing:
    st.error(f"Missing required columns: {', '.join(missing)}")
    st.stop()

st.subheader("Data preview")
st.dataframe(raw.head(20), use_container_width=True)

# ---------- Cleaning (all in pandas) ----------
df = raw[REQUIRED_COLUMNS].copy()
df["posted_at"] = pd.to_datetime(df["posted_at"], errors="coerce")
for c in NUMERIC_COLUMNS:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df["caption"] = df["caption"].fillna("").astype(str)
df["platform"] = df["platform"].astype(str).str.strip()
df["post_type"] = df["post_type"].astype(str).str.strip()

bad = df["posted_at"].isna() | df[NUMERIC_COLUMNS].isna().any(axis=1)
if bad.any():
    st.warning(f"{int(bad.sum())} row(s) had an unparseable date or non-numeric "
               "likes/comments/shares and were excluded.")
df = df[~bad].copy()
if df.empty:
    st.error("No valid rows remain after cleaning.")
    st.stop()

odd_p = set(df["platform"]) - set(VALID_PLATFORMS)
odd_t = set(df["post_type"]) - set(VALID_TYPES)
if odd_p or odd_t:
    st.warning(f"Unexpected values found. Platforms: {sorted(odd_p)}, post types: {sorted(odd_t)}")

# ---------- Metrics ----------
df["engagement"] = (W_LIKES * df["likes"] + W_COMMENTS * df["comments"]
                    + W_SHARES * df["shares"])
df["day"] = df["posted_at"].dt.day_name()
df["hour"] = df["posted_at"].dt.hour

by_type = df.groupby("post_type")["engagement"].mean().sort_values(ascending=False)
by_day = df.groupby("day")["engagement"].mean().reindex(DAY_ORDER).fillna(0)
by_hour = df.groupby("hour")["engagement"].mean().reindex(range(24)).fillna(0)

best_day = by_day.idxmax()
best_hour = int(by_hour.idxmax())
BEST_TIME = f"{best_day} {best_hour:02d}:00"  # slot passed to the AI and verified

if df["engagement"].sum() == 0:
    st.warning("All posts have zero engagement, so the best time slot is not meaningful.")

st.subheader("Engagement summary")
st.markdown(f"**Engagement score** = {W_LIKES} × likes + {W_COMMENTS} × comments "
            f"+ {W_SHARES} × shares")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Posts analysed", len(df))
c2.metric("Avg engagement", f"{df['engagement'].mean():.1f}")
c3.metric("Best day", best_day)
c4.metric("Best hour", f"{best_hour:02d}:00")

st.subheader("Engagement charts")
ch1, ch2, ch3 = st.columns(3)
with ch1:
    st.caption("Average engagement by post type")
    st.bar_chart(by_type)
with ch2:
    st.caption("Average engagement by day")
    st.bar_chart(by_day)
with ch3:
    st.caption("Average engagement by hour")
    st.bar_chart(by_hour)

# ---------- Top 10 and caption patterns ----------
top10 = df.nlargest(10, "engagement")
caps = top10["caption"]
stats = {
    "top_posts_count": int(len(top10)),
    "avg_caption_length_chars": round(float(caps.str.len().mean()), 1),
    "avg_hashtags_per_caption": round(float(caps.str.count("#").mean()), 2),
    "captions_with_question_mark": int(caps.str.contains(r"\?", regex=True).sum()),
    "emoji_only_captions": int((~caps.str.contains(r"[A-Za-z0-9]", regex=True)).sum()),
    "avg_engagement_top10": round(float(top10["engagement"].mean()), 1),
    "post_type_counts_top10": top10["post_type"].value_counts().to_dict(),
    "platform_counts_top10": top10["platform"].value_counts().to_dict(),
    "best_time_slot": BEST_TIME,
}
top_posts = top10[["platform", "post_type", "caption", "engagement"]].to_dict("records")

st.subheader("Top 10 posts (by engagement score)")
st.dataframe(top10[["post_id", "platform", "post_type", "posted_at",
                    "caption", "engagement"]], use_container_width=True)
st.json(stats, expanded=False)

# ---------- AI section ----------
st.subheader("AI features")
api_key = get_api_key()
if not api_key:
    st.error("GROQ_API_KEY not found. Add it to .streamlit/secrets.toml, an environment "
             "variable, or a .env file. See .env.example.")
    st.stop()
client = Groq(api_key=api_key)

# Only computed stats and the 10 top posts are sent, never the whole CSV.
stats_json = json.dumps(stats, indent=2)
posts_json = json.dumps(top_posts, indent=2, default=str)

b1, b2 = st.columns(2)
if b1.button("Identify caption patterns"):
    with st.spinner("Analysing captions..."):
        prompt = (PATTERN_PROMPT.replace("{STATS_JSON}", stats_json)
                  .replace("{TOP_POSTS_JSON}", posts_json))
        text = call_groq(client, prompt)
    if text:
        st.markdown(text)

if b2.button("Generate 5 post ideas"):
    with st.spinner("Generating ideas..."):
        prompt = (IDEAS_PROMPT.replace("{STATS_JSON}", stats_json)
                  .replace("{TOP_POSTS_JSON}", posts_json)
                  .replace("{BEST_TIME}", BEST_TIME))
        text = call_groq(client, prompt)
    if text:
        try:
            ideas = parse_ideas(text)
        except Exception as e:
            st.error(f"The AI returned invalid JSON: {e}")
            st.stop()
        existing = set(df["caption"].str.strip().str.lower())
        valid, problems = validate_ideas(ideas, BEST_TIME, existing)
        for p in problems:
            st.warning(p)
        if not valid:
            st.error("No valid ideas were returned. Please try again.")
        else:
            if len(valid) < 5:
                st.warning(f"Only {len(valid)} of 5 ideas passed validation.")
            for n, idea in enumerate(valid, 1):
                with st.container(border=True):
                    st.markdown(f"**Idea {n}: {idea['platform']} · {idea['post_type']}**")
                    st.caption(f"Best time: {idea['best_time']}")
                    st.code(idea["caption"], language=None)  # use the copy icon (top right)
                    flagged = sensitive_hashtags(idea["caption"])
                    if flagged:
                        st.warning(f"Check these hashtags before use: {', '.join(flagged)}")

# ---------- Responsible AI ----------
st.divider()
st.caption("Responsible AI: all numbers and the best time slot are computed in pandas. "
           "AI writes caption text only. Review all AI output and hashtags before posting. "
           "Use synthetic data only.")
