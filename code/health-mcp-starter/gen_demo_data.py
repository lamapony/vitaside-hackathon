#!/usr/bin/env python3
"""
VitaSide demo-data generator.

Creates a deterministic ~90-day Omi-style vault with planted, explainable
associations so the demo always has a stable evidence fixture.

Planted ground-truth (so what-if simulations have something real to find):
  - late caffeine (evening)            -> poor sleep same night
  - poor sleep                         -> stress + low mood the NEXT day (lag 1)
  - exercise                           -> good mood same day, better sleep that night
  - high stress streak                 -> symptom_pain (headache) within 1-2 days

Output goes to ./demo-data/<vault>/050 Daily Omi/Conversations/<year>/<month>/<file>.md
Point the MCP server at it with OMI_VAULT_PATH=.../demo-data/<vault>

This is clearly synthetic DEMO data. No real personal information.
"""
import os
import random
import datetime
from pathlib import Path

SEED = 42
DAYS = 90
DEFAULT_END_DATE = datetime.date(2026, 6, 29)
OUT_VAULT = Path(__file__).parent / "demo-data" / "vault"

# English note fragments per signal (match the server's SIGNAL_PATTERNS regexes)
FRAGMENTS = {
    "sleep_poor": [
        "Slept poorly again last night, woke up exhausted.",
        "Insomnia — tossed until 3am, barely got any sleep.",
        "Woke up several times, sleep was fragmented and restless.",
    ],
    "sleep_good": [
        "Slept great and woke up feeling refreshed.",
        "Solid good sleep — finally caught up on rest.",
    ],
    "stress": [
        "High stress at work, nerves on edge all day.",
        "Anxiety and tension worrying about the deadline.",
        "Burned out again, feeling overloaded.",
    ],
    "mood_low": [
        "Low mood today, kind of flat and apathetic.",
        "Sad and heavy day, everything felt gloomy.",
        "Feeling drained and empty inside.",
    ],
    "mood_good": [
        "Great mood today, energetic and upbeat.",
        "Happy and inspired, good energy.",
    ],
    "symptom_pain": [
        "Headache since morning, migraine won't quit.",
        "Pulsing headache second day running, weak and tired.",
    ],
    "exercise": [
        "Morning run and a light workout.",
        "Good gym session and an evening walk.",
    ],
    "caffeine_late": [
        "Had coffee before bed — probably a mistake.",
        "Late espresso, caffeine too close to sleep.",
    ],
    "social": [
        "Met friends, good conversation.",
    ],
    "migraine_episode": [
        "Pulsing migraine this morning, took ibuprofen.",
        "Headache won't go away, took sumatriptan.",
        "Migraine with nausea, dark room and rest.",
    ],
    "bipolar_med": [
        "Took lithium this morning as usual.",
        "Took my meds on schedule.",
    ],
    "bipolar_elevated": [
        "Only three hours sleep but wired with energy.",
        "Racing ideas, couldn't sleep, feeling on edge.",
    ],
    "bipolar_irritable": [
        "Irritable over small things, snapping at everyone.",
    ],
}


def pick(rng, key):
    return rng.choice(FRAGMENTS[key])


def build_day_signals(rng, day_idx, history):
    """Return (fragments, time, planted_flags) for a day, honoring planted correlations."""
    frags = []
    flags = {"caffeine_late": False, "sleep_poor": False, "exercise": False,
             "stress": False, "mood_low": False}

    # Base: exercise ~40% of days
    if rng.random() < 0.4:
        frags.append(pick(rng, "exercise"))
        flags["exercise"] = True

    # Late caffeine ~35% of days
    if rng.random() < 0.35:
        frags.append(pick(rng, "caffeine_late"))
        flags["caffeine_late"] = True

    # Sleep quality depends on caffeine + exercise
    p_poor = 0.25
    if flags["caffeine_late"]:
        p_poor += 0.45
    if flags["exercise"]:
        p_poor -= 0.15
    p_poor = max(0.05, min(0.9, p_poor))
    if rng.random() < p_poor:
        frags.append(pick(rng, "sleep_poor"))
        flags["sleep_poor"] = True
    else:
        frags.append(pick(rng, "sleep_good"))

    # Yesterday's poor sleep -> today's stress + low mood (lag 1)
    prev = history[-1] if history else None
    stress_boost = 0.4 if (prev and prev.get("sleep_poor")) else 0.12
    if rng.random() < stress_boost:
        frags.append(pick(rng, "stress"))
        flags["stress"] = True

    mood_low_boost = 0.45 if (prev and prev.get("sleep_poor")) else 0.1
    if flags["exercise"]:
        mood_low_boost -= 0.2
    if rng.random() < max(0.03, mood_low_boost):
        frags.append(pick(rng, "mood_low"))
        flags["mood_low"] = True
    elif flags["exercise"] and rng.random() < 0.5:
        frags.append(pick(rng, "mood_good"))

    # Stress streak (2 days) -> headache / migraine
    prev_stress = prev and prev.get("stress")
    if flags["stress"] and prev_stress:
        if rng.random() < 0.72:
            frags.append(pick(rng, "symptom_pain"))
        if rng.random() < 0.35:
            frags.append(pick(rng, "migraine_episode"))
    elif flags["stress"] and rng.random() < 0.08:
        frags.append(pick(rng, "symptom_pain"))
    if rng.random() < 0.2:
        frags.append(pick(rng, "social"))

    # Standalone migraine / headache days (~12% for journal demo)
    if rng.random() < 0.12:
        frags.append(pick(rng, "migraine_episode"))
    if rng.random() < 0.12:
        frags.append(pick(rng, "bipolar_med"))
    if rng.random() < 0.06:
        frags.append(pick(rng, "bipolar_elevated"))
    if rng.random() < 0.05:
        frags.append(pick(rng, "bipolar_irritable"))

    return frags, flags


def _end_date() -> datetime.date:
    raw = os.getenv("VITASIDE_DEMO_END_DATE")
    if not raw:
        return DEFAULT_END_DATE
    try:
        return datetime.date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("VITASIDE_DEMO_END_DATE must use YYYY-MM-DD") from exc


def _clear_generated_notes() -> None:
    conversations = OUT_VAULT / "050 Daily Omi" / "Conversations"
    if not conversations.exists():
        return
    for path in conversations.rglob("*.md"):
        if "source: omi-demo" in path.read_text(encoding="utf-8", errors="ignore"):
            path.unlink()
    for directory in sorted(
        (path for path in conversations.rglob("*") if path.is_dir()),
        key=lambda path: len(path.parts),
        reverse=True,
    ):
        try:
            directory.rmdir()
        except OSError:
            pass


def main():
    rng = random.Random(SEED)
    end_date = _end_date()
    start = end_date - datetime.timedelta(days=DAYS - 1)
    history = []
    written = 0
    _clear_generated_notes()

    for i in range(DAYS):
        d = start + datetime.timedelta(days=i)
        frags, flags = build_day_signals(rng, i, history)
        history.append(flags)
        if not frags:
            continue

        hour = rng.choice([8, 9, 13, 19, 21, 22])
        minute = rng.randint(0, 59)
        speaker = "Me"
        body_lines = []
        for j, f in enumerate(frags):
            mm = j * 2
            ss = rng.randint(0, 59)
            body_lines.append(f"**{speaker}** [{mm:02d}:{ss:02d}]: {f}")

        content = (
            f"---\n"
            f"date: {d.isoformat()}\n"
            f"time: {hour:02d}:{minute:02d}\n"
            f"source: omi-demo\n"
            f"---\n\n"
            f"# Daily conversation {d.isoformat()}\n\n"
            + "\n".join(body_lines)
            + "\n"
        )

        out_dir = OUT_VAULT / "050 Daily Omi" / "Conversations" / f"{d.year}" / f"{d.month:02d}"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{d.isoformat()}.md").write_text(content, encoding="utf-8")
        written += 1

    print(f"Generated {written} demo Omi notes over {DAYS} days at:")
    print(f"  {OUT_VAULT}")
    print(f"\nUse it:\n  OMI_VAULT_PATH=\"{OUT_VAULT}\" python3 health-pattern-mcp.py")


if __name__ == "__main__":
    main()
