"""Run every experiment once on the held-out test split, for both styles, and record the output.

The test melodies are used only here, after the model was frozen (all choices were made with
cross-validation and validation). The report is written to experiments/results/final.md with the
commit it was run on, so the numbers in the thesis can be traced back to the exact code.

A style added later gets its own run (and report) on its own test split, without looking at the
other styles' test melodies again.

Usage: python experiments/run_final.py [style ...]   (default: every style)
"""

import subprocess
import sys
import time
from datetime import date
from pathlib import Path

from mezzanine.generator.corpus import STYLES

HERE = Path(__file__).resolve().parent
EXPERIMENTS = [
    "markov_order.py",
    "bar_rhythm.py",
    "harmonic_coherence.py",
    "phrase_cadence.py",
    "candidate_diversity.py",
    "harmonization.py",
    "simulated_user.py",
]


def run(script: str, style: str) -> str:
    result = subprocess.run(
        [sys.executable, str(HERE / script), "--final", "--style", style],
        capture_output=True, text=True, check=True, cwd=HERE,
    )
    return result.stdout.strip()


def main() -> None:
    styles = sys.argv[1:] or list(STYLES)
    if unknown := set(styles) - set(STYLES):
        raise SystemExit(f"Unknown style(s): {', '.join(unknown)}")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=HERE).stdout.strip()
    # Reports in results/ don't count: they are what this script writes
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--", "../src", ".", ":!results"], capture_output=True, text=True, cwd=HERE
    ).stdout.strip()
    if dirty:
        raise SystemExit("Commit the code first: the report must match a commit exactly.")
    lines = [
        "# Final evaluation on the test split",
        "",
        f"Run on {date.today().isoformat()} at commit `{commit}`, with `python experiments/run_final.py {' '.join(sys.argv[1:])}`.".replace(" `.", "`."),
        "The model was frozen before this run; the test melodies were not used for any decision.",
        "",
    ]
    for style in styles:
        lines += [f"## {style.capitalize()}", ""]
        for script in EXPERIMENTS:
            started = time.perf_counter()
            output = run(script, style)
            print(f"{style} {script}: {time.perf_counter() - started:.0f} s", flush=True)
            lines += [f"### `{script}`", "", "```", output, "```", ""]
    report = HERE / "results" / ("final.md" if styles == list(STYLES) else f"final-{'-'.join(styles)}.md")
    report.write_text("\n".join(lines))
    print(f"Wrote {report}")


if __name__ == "__main__":
    main()
