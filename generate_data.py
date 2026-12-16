import os
import random
from datetime import datetime, timedelta

import pandas as pd

random.seed(42)
N_ROWS = 140
PLATFORMS = ["Instagram", "LinkedIn", "X"]
TYPES = ["Image", "Video", "Carousel", "Text"]
TYPE_BOOST = {"Image": 1.0, "Video": 1.8, "Carousel": 1.5, "Text": 0.7}
DAY_BOOST = {0: 0.9, 1: 1.0, 2: 1.1, 3: 1.0, 4: 1.6, 5: 1.2, 6: 0.8}  # Fri best

TOPICS = ["our weekend workshop", "the new coding club session", "campus fest prep",
          "a behind-the-scenes look at rehearsals", "our alumni meetup",
          "the monthly quiz night", "volunteer day", "the new member welcome"]
TEMPLATES = [
    "Join us for {t}! Tag a friend who should come along. #club #community",
    "Have you seen {t}? Tell us what you think in the comments! #campus",
    "Big news: {t} is happening soon. Save the date. #events #students",
    "What was your favourite moment from {t}? #throwback #community",
    "Here is a quick look at {t}. See you there! #club",
    "Ready for {t}? Drop a comment if you are in! #learning #fun",
]

rows = []
start = datetime(2025, 1, 1)
for i in range(1, N_ROWS + 1):
    ts = start + timedelta(days=random.randint(0, 119),
                           hours=random.randint(8, 22), minutes=random.randint(0, 59))
    ptype = random.choice(TYPES)
    platform = random.choice(PLATFORMS)
    caption = random.choice(TEMPLATES).format(t=random.choice(TOPICS))
    # Boost evenings (18-20h) so a clear best hour exists
    hour_boost = 1.7 if 18 <= ts.hour <= 20 else 1.0
    q_boost = 1.3 if "?" in caption else 1.0
    base = TYPE_BOOST[ptype] * DAY_BOOST[ts.weekday()] * hour_boost * q_boost
    likes = int(random.gauss(60, 15) * base)
    comments = int(random.gauss(8, 3) * base)
    shares = int(random.gauss(5, 2) * base)
    rows.append([f"P{i:04d}", platform, ptype, ts.strftime("%Y-%m-%d %H:%M"),
                 caption, max(likes, 0), max(comments, 0), max(shares, 0)])

df = pd.DataFrame(rows, columns=["post_id", "platform", "post_type", "posted_at",
                                 "caption", "likes", "comments", "shares"])

# Edge cases: zero-engagement posts and emoji-only captions
df.loc[[3, 17, 42], ["likes", "comments", "shares"]] = 0
df.loc[[8, 25], "caption"] = ["🎉🎉🔥", "😍👏"]

os.makedirs("data", exist_ok=True)
df.to_csv("data/social_posts.csv", index=False)
print(f"Saved {len(df)} rows to data/social_posts.csv")
