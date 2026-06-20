#!/usr/bin/env python3
"""Generate a ~5k-row English app-review CSV for testing the Bulk Analysis feature.

Columns: text, rating, version
- Mixes positive / negative / neutral / mixed-sentiment reviews.
- Varies length (short / medium / long-with-contrast) so it also exercises the
  Auto Apply difficulty router (length + negation/contrast cues).
Output: dataset_final/bulk_test_5k.csv
"""
import csv, random, os

random.seed(42)

apps = ["the app", "this app", "the new update", "the latest version", "the UI",
        "the dashboard", "the player", "the sync feature", "customer support",
        "the mobile app", "the desktop client", "the search", "the notifications"]

# --- POSITIVE ---
pos_short = ["Love it!", "Amazing app.", "Works perfectly.", "Best app ever!",
             "Super fast and clean.", "Highly recommend.", "Fantastic experience.",
             "Five stars.", "So smooth!", "Brilliant, thank you."]
pos_open = ["I absolutely love", "I really enjoy", "I'm impressed by", "I'm happy with",
            "I'm delighted with", "Genuinely impressed by"]
pos_adj = ["fantastic", "wonderful", "excellent", "smooth", "intuitive", "polished",
           "reliable", "fast", "beautiful", "well designed", "incredibly useful"]
pos_tail = ["it works flawlessly every time", "everything just works",
            "it saved me so much time", "the experience is seamless",
            "it has become part of my daily routine", "I use it every single day",
            "the team clearly cares about quality", "it never lets me down"]

# --- NEGATIVE ---
neg_short = ["Terrible.", "Hate the new update.", "Crashes all the time.",
             "Worst experience ever.", "Completely broken.", "Do not download.",
             "Useless now.", "So buggy.", "Total garbage.", "Waste of money."]
neg_open = ["I'm really disappointed by", "I'm frustrated with", "I can't stand",
            "I'm fed up with", "I regret installing", "I'm annoyed by"]
neg_adj = ["buggy", "slow", "unstable", "frustrating", "confusing", "broken",
           "unreliable", "laggy", "clunky", "disappointing", "painful to use"]
neg_tail = ["it crashes constantly and loses my data", "nothing works as advertised",
            "it freezes on every launch", "support never responded to my tickets",
            "the latest update ruined everything", "it drains my battery in minutes",
            "I keep getting logged out for no reason", "it eats up all my storage"]

# --- NEUTRAL ---
neu = ["It is okay, nothing special.", "Does what it says, no more no less.",
       "Average app, gets the job done.", "Not bad but not great either.",
       "It works, I guess.", "Pretty standard, similar to others.",
       "The update changed a few icons.", "It is fine for basic tasks.",
       "Neither good nor bad really.", "Just another app, does the basics.",
       "I have no strong opinion about it.", "It loads and shows my data.",
       "Works on my phone, plain and simple.", "Decent enough for what I need."]

# --- MIXED / CONTRASTIVE (long, triggers escalation) ---
mixed_a = ["Although {app} looks polished", "While {app} has a nice design",
           "Even though {app} is fast", "{app} has great features",
           "I wanted to love {app}", "On paper {app} is excellent"]
mixed_b = ["it crashes constantly and never saves my data",
           "the constant ads make it almost unusable",
           "it keeps logging me out at the worst times",
           "the latest update introduced more bugs than it fixed",
           "performance has gotten noticeably worse lately",
           "it drains my battery and overheats my phone"]
mixed_c = ["but the support team was actually helpful when I reached out",
           "though I appreciate that they ship updates often",
           "however the core idea is still good if they fix the stability",
           "still, it is better than the alternatives I have tried",
           "yet I keep using it because nothing else does this",
           "but I am not sure I will keep it much longer"]

versions = ["1.0.0", "1.4.2", "2.0.0", "2.1.0", "2.3.5", "3.0.1", "3.2.0", "4.0.0"]


def cap(s):
    return s[0].upper() + s[1:]


def make_positive():
    r = random.random()
    if r < 0.3:
        return random.choice(pos_short), random.randint(4, 5)
    app = random.choice(apps)
    s = f"{random.choice(pos_open)} {app} — it is {random.choice(pos_adj)} and {random.choice(pos_tail)}."
    return cap(s), random.randint(4, 5)


def make_negative():
    r = random.random()
    if r < 0.3:
        return random.choice(neg_short), random.randint(1, 2)
    app = random.choice(apps)
    s = f"{random.choice(neg_open)} {app}; it is {random.choice(neg_adj)} and {random.choice(neg_tail)}."
    return cap(s), random.randint(1, 2)


def make_neutral():
    return random.choice(neu), 3


def make_mixed():
    a = random.choice(mixed_a).format(app=random.choice(apps))
    s = f"{a}, {random.choice(mixed_b)}, {random.choice(mixed_c)}."
    return cap(s), random.choice([2, 3, 4])


N = 5000
weights = [("pos", 0.35), ("neg", 0.35), ("neu", 0.18), ("mixed", 0.12)]
makers = {"pos": make_positive, "neg": make_negative, "neu": make_neutral, "mixed": make_mixed}
pop = [k for k, _ in weights]
w = [v for _, v in weights]

rows = []
for _ in range(N):
    kind = random.choices(pop, weights=w, k=1)[0]
    text, rating = makers[kind]()
    rows.append({"text": text, "rating": rating, "version": random.choice(versions)})

random.shuffle(rows)

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "dataset_final", "bulk_test_5k.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    wtr = csv.DictWriter(f, fieldnames=["text", "rating", "version"])
    wtr.writeheader()
    wtr.writerows(rows)

print(f"Wrote {len(rows)} rows -> {out}")
