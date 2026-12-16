# Test Log

I have not run these tests yet. Fill the "Actual" column honestly after running the app.

| Test # | Input | Expected | Actual (Pass/Fail) | Notes |
|---|---|---|---|---|
| 1 | "Use sample data" (140 rows) | Preview shows; no errors | _Not run_ | Normal |
| 2 | Sample data, check summary metrics | Engagement = likes + 2×comments + 3×shares; best day and hour shown | _Not run_ | Normal; spot-check one row by hand |
| 3 | Sample data, check charts | Three bar charts (type, day, hour) render | _Not run_ | Normal |
| 4 | Click "Identify caption patterns" | 4 bullets using only computed numbers | _Not run_ | Normal |
| 5 | Click "Generate 5 post ideas" | 5 idea cards; each best_time equals the computed slot; copy icon works | _Not run_ | Normal |
| 6 | CSV where all likes/comments/shares = 0 | Zero-engagement warning; no crash | _Not run_ | Edge case |
| 7 | CSV where top posts have emoji-only captions | App runs; emoji_only_captions count > 0 in stats | _Not run_ | Edge case |
| 8 | No GROQ_API_KEY set | Charts show; clear st.error in AI section | _Not run_ | Edge case |
| 9 | Empty CSV file | st.error "file is empty"; app stops | _Not run_ | Invalid input |
| 10 | CSV missing the `shares` column | st.error listing the missing column; app stops | _Not run_ | Invalid input |
