"""MADE-UP stand-ins for the values the paper does not print: gross savings rates of each domain.

The draws come from a seeded generator over wide ranges set in settings.json. They are not the authors' values and are not
tuned to any printed number. Every row carries the mark MADE UP.
"""
import csv
import random


def make_rates(domain_lists, st):
    rng = random.Random(st["seed"])
    lo_a, lo_b = st["gross_low_range"]
    r_a, r_b = st["high_over_low_range"]
    rows = []
    for group in sorted(domain_lists):
        for d in domain_lists[group]:
            lo = rng.uniform(lo_a, lo_b)
            hi = lo * rng.uniform(r_a, r_b)
            rows.append({"group": group, "domain": d, "gross_low": round(lo, 4), "gross_high": round(hi, 4),
                         "mark": "MADE UP"})
    return rows


def write_rates(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["group", "domain", "gross_low", "gross_high", "mark"], delimiter="\t")
        w.writeheader()
        w.writerows(rows)

