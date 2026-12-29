"""Checks of the chain. Exit code 1 when any check fails.

Usage: python3 test/test_chain.py <inputs folder> [--paper <paper text>] [--code <code folder>] [--checks <file>]

1. A toy chain with values that are not the paper's, computed by hand below.
2. Invariants of the full run (on NHE revenue and the MADE-UP stand-ins); 2b. the run against a chain written apart.
3. Steps that run on values the paper prints, against the printed result of that step (targets in printed_targets.tsv).
4. Diagnostics, reported and never passed or failed.
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("inputs")
ap.add_argument("--paper", default=None)
ap.add_argument("--code", default=os.path.join(os.path.dirname(HERE), "code"))
ap.add_argument("--checks", default=None)
a = ap.parse_args()
sys.path.insert(0, a.code)
import chain  # noqa: E402
import run_all  # noqa: E402

lines, failed = [], 0


def check(name, got, want, tol=1e-9, rel=None):
    global failed
    if rel is not None:
        ok = want != 0 and abs(got - want) / abs(want) <= rel and (got > 0) == (want > 0)
    else:
        ok = abs(got - want) <= tol
    failed += not ok
    lines.append(f"{'passed' if ok else 'FAILED'}\t{name}\tours {got:.4f}\ttarget {want:.4f}")


def truth(name, ok, detail=""):
    global failed
    failed += not ok
    lines.append(f"{'passed' if ok else 'FAILED'}\t{name}\t{detail}")


# 1. Toy chain, by hand. Costs 100 - 10 = 90; split 20/50/30 percent = 18 / 45 / 27.
check("toy total costs", chain.total_costs(100, 10), 90)
cats = chain.split_costs(90, {"admin": 0.2, "med_labor": 0.5, "med_nonlabor": 0.3})
check("toy admin dollars", cats["admin"], 18)
check("toy labor dollars", cats["med_labor"], 45)
# Domains: a (admin, 10-20 percent), m (medical, 5-10), q (labor only, 2-4); expense = half of gross.
# a: 18 x 5% = 0.9, 18 x 10% = 1.8. m: 72 x 2.5% = 1.8, 72 x 5% = 3.6. q: 45 x 1% = 0.45, 45 x 2% = 0.9.
g = chain.size_group("hospitals", cats, [("a", "admin"), ("m", "medical"), ("q", "medical")],
                     {"a": (0.10, 0.20), "m": (0.05, 0.10), "q": (0.02, 0.04)}, 0.5, {"hospitals:q"})
check("toy group net low", g["low"], 3.15)
check("toy group net high", g["high"], 6.30)
check("toy group gross low", g["gross_low"], 6.30)
check("toy medical domain low (base 72)", g["by_domain"]["m"][0], 1.8)
check("toy admin part high", g["admin_high"], 1.8)
# Scaling, rate reading: costs 0.5 x 200 = 100; savings 0.6 x (10/200) x 100 = 3 and 0.6 x (20/200) x 100 = 6.
c, s = chain.scale_group(200, (10, 20), 0.5, 0.6, "rate")
check("toy scaled costs", c, 100)
check("toy scaled savings low", s[0], 3)
check("toy scaled savings high", s[1], 6)
c, s = chain.scale_group(200, (10, 20), 0.5, 0.6, "dollars")
check("toy scaled savings high, dollar reading", s[1], 12)
lo, hi = chain.combine({"x": (1, 2), "y": (3, 5)})
check("toy total low", lo, 4)
check("toy total high", hi, 7)

# 2. Invariants of the full run.
settings = json.load(open(os.path.join(a.code, "settings.json")))
paper = a.paper or os.path.join(a.inputs, "paper.txt")
b = run_all.build(a.inputs, paper, settings)
res, groups, costs, total = run_all.run(b, settings)
pr = b["pr"]
for gname, (l, h) in groups.items():
    truth(f"low end below high end: {gname}", 0 < l <= h, f"{l:.2f} to {h:.2f}")
for gname in res:
    truth(f"net below gross: {gname}", res[gname]["low"] < res[gname]["gross_low"],
          f"{res[gname]['low']:.2f} < {res[gname]['gross_low']:.2f}")
    check(f"cost categories add to total costs: {gname}", sum(b["cats"][gname].values()), b["costs"][gname], 1e-6)
    check(f"domains add to group total: {gname}", sum(v[1] for v in res[gname]["by_domain"].values()),
          res[gname]["high"], 1e-6)
    base_sum = sum(chain.domain_base(gname, chain.alignment(gname, lean, d, b["cats"][gname],
                   pr.get("labor_only_domain", set())), b["cats"][gname]) for d, lean in b["kept"][gname])
    admin_n = sum(1 for _, lean in b["kept"][gname] if lean == "admin")
    med_n = len(b["kept"][gname]) - admin_n
    lab_only = sum(1 for d, _ in b["kept"][gname] if f"{gname}:{d}" in pr.get("labor_only_domain", set()))
    med = sum(v for k, v in b["cats"][gname].items() if k != "admin")
    want = admin_n * b["cats"][gname]["admin"] + (med_n - lab_only) * med + lab_only * b["cats"][gname].get("med_labor", 0)
    check(f"each domain counts its categories once: {gname}", base_sum, want, 1e-6)
check("public payers' costs = printed ratio x private payers' costs", costs["public_payers"],
      pr["public_cost_ratio"] * costs["private_payers"], 1e-6)
check("public payers' rate = printed ratio x private payers' rate", groups["public_payers"][1] / costs["public_payers"],
      pr["public_savings_ratio"] * groups["private_payers"][1] / costs["private_payers"], 1e-9)
check("other sites' costs = printed ratio x physician groups' costs", costs["other_sites"],
      pr["other_cost_ratio"] * costs["physician_groups"], 1e-6)
check("other sites' rate = printed ratio x physician groups' rate", groups["other_sites"][1] / costs["other_sites"],
      pr["other_savings_ratio"] * groups["physician_groups"][1] / costs["physician_groups"], 1e-9)
check("total = sum of the five groups (low)", total[0], sum(v[0] for v in groups.values()), 1e-6)
truth("domains read from the paper: 8 + 8 + 5 kept", [len(b["kept"][k]) for k in
      ("hospitals", "physician_groups", "private_payers")] == [8, 8, 5], str({k: len(v) for k, v in b["kept"].items()}))
for gname, src in (("public_payers", "private_payers"), ("other_sites", "physician_groups")):
    ratio = pr["public_savings_ratio"] if gname == "public_payers" else pr["other_savings_ratio"]
    if settings["scale_reading"] == "rate":
        check(f"{gname}' rate = printed ratio x {src}' rate (low end)", groups[gname][0] / costs[gname],
              ratio * groups[src][0] / costs[src], 1e-9)


# 2b. Second check (29 December 2026): the whole run computed again by code written apart from code/, with its own
# reader of the CMS file. Only the domain lists and their lean come from the run (read from the paper's text), and the
# MADE-UP rates. Every group, low and high end, must agree.
def independent(zip_path, settings, pr, kept, rate_rows):
    import io
    import zipfile
    with zipfile.ZipFile(zip_path) as z:
        rows = list(csv.reader(io.StringIO(z.read([n for n in z.namelist() if n.lower().endswith(".csv")][0])
                                           .decode("latin-1"))))
    hdr = [r for r in rows if r and r[0].startswith("Expenditure Amount")][0]
    col = hdr.index(settings["nhe_year"])
    val = lambda r: float(r[col].replace(",", "")) / 1000.0
    labels = [r[0].strip() if r else "" for r in rows]
    nhe = {k: val(rows[labels.index(settings["nhe_lines"][k])]) for k in ("hospitals", "physician_groups",
                                                                             "national_total")}
    block = {"under_total_nhe": "Total National Health Expenditures",
             "under_personal_health_care": "Personal Health Care"}[settings["phi_line"]]
    i = labels.index(block)
    nhe["private_payers"] = val(rows[i + 1 + labels[i + 1:].index(settings["nhe_lines"]["private_payers"])])
    rev = dict(nhe)
    if settings["hospital_revenue_source"] == "printed":
        rev["hospitals"] = pr["hospital_revenue_printed"]
    m = pr["hospital_ebit"] / pr["hospital_revenue_printed"]
    cost = {"hospitals": rev["hospitals"] - pr["hospital_ebit"], "physician_groups": rev["physician_groups"] * (1 - m),
            "private_payers": rev["private_payers"] * (1 - m)}
    h_all = pr["hospital_admin"] + pr["hospital_med_labor"] + pr["hospital_med_nonlabor"]
    lab = pr["hospital_med_labor"] / (pr["hospital_med_labor"] + pr["hospital_med_nonlabor"])
    adm = {"hospitals": pr["hospital_admin"] / h_all, "physician_groups": pr["physician_admin_share"],
           "private_payers": pr["payer_admin_share"]}
    r = {}
    for row in rate_rows:
        r[(row["group"], row["domain"])] = (row["gross_low"], row["gross_high"])
    keep = 1 - settings["standins"]["expense_share_of_gross"]
    only = pr.get("labor_only_domain", set())
    out = {}
    for g in ("hospitals", "physician_groups", "private_payers"):
        a_d = cost[g] * adm[g]
        med = cost[g] - a_d
        ends = [0.0, 0.0]
        for d, lean in kept[g]:
            base = a_d if lean == "admin" else (med * lab if f"{g}:{d}" in only else med)
            for e in (0, 1):
                ends[e] += r[(g, d)][e] * keep * base
        out[g] = tuple(ends)
    for g, src, cr, sr in (("public_payers", "private_payers", pr["public_cost_ratio"], pr["public_savings_ratio"]),
                           ("other_sites", "physician_groups", pr["other_cost_ratio"], pr["other_savings_ratio"])):
        f = sr * cr if settings["scale_reading"] == "rate" else sr
        out[g] = (f * out[src][0], f * out[src][1])
    return nhe, out


nhe_ind, ind = independent(os.path.join(a.inputs, "nhe2025.zip"), settings, pr, b["kept"], b["rates"])
for k in ("hospitals", "physician_groups", "private_payers", "national_total"):
    check(f"NHE 2019 line read again apart from code/: {k}", b["nhe"][k], nhe_ind[k], 1e-9)
for gname in ("hospitals", "physician_groups", "private_payers", "public_payers", "other_sites"):
    for e, end in ((0, "low"), (1, "high")):
        check(f"run against the chain written apart from code/: {gname}, {end}", groups[gname][e], ind[gname][e], 1e-6)

# 3. Steps on printed values, against the printed result of the step (match rule: within 4 percent and the same direction).
tg = {r["name"]: float(r["value"]) for r in csv.DictReader(open(os.path.join(HERE, "printed_targets.tsv")),
                                                            delimiter="\t")}
check("hospital costs from printed revenue and EBIT", chain.total_costs(pr["hospital_revenue_printed"],
      pr["hospital_ebit"]), tg["hospital_costs"], rel=0.04)
check("hospital cost categories add up", pr["hospital_admin"] + pr["hospital_med_labor"] + pr["hospital_med_nonlabor"],
      tg["hospital_costs"], rel=0.04)
c, _ = chain.scale_group(tg["private_payer_costs"], (1, 1), pr["public_cost_ratio"], pr["public_savings_ratio"])
check("public payers' costs from printed private payers' costs", c, tg["public_payer_costs"], rel=0.04)
check("public payers' costs round to printed digits", round(c), tg["public_payer_costs"])
c, _ = chain.scale_group(tg["physician_costs"], (1, 1), pr["other_cost_ratio"], pr["other_savings_ratio"])
check("other sites' costs from printed physician groups' costs", c, tg["other_site_costs"], rel=0.04)
check("hospital revenue, NHE current release against printed (input check)", b["nhe"]["hospitals"],
      pr["hospital_revenue_printed"], rel=0.04)

# 4. Diagnostics (no pass or fail).
diag = []
for rd in ("rate", "dollars"):
    _, sp = chain.scale_group(tg["private_payer_costs"], (tg["private_low"], tg["private_high"]),
                              pr["public_cost_ratio"], pr["public_savings_ratio"], rd)
    _, so = chain.scale_group(tg["physician_costs"], (tg["physician_low"], tg["physician_high"]),
                              pr["other_cost_ratio"], pr["other_savings_ratio"], rd)
    diag.append(f"scaling of printed group totals, {rd} reading: public payers {sp[0]:.1f} to {sp[1]:.1f} "
                f"(printed {tg['public_low']:.0f} to {tg['public_high']:.0f}); other sites {so[0]:.1f} to {so[1]:.1f} "
                f"(printed {tg['other_low']:.0f} to {tg['other_high']:.0f})")
diag.append(f"NHE 2019, current release (billions): hospitals {b['nhe']['hospitals']:.1f}, physician and clinical "
            f"{b['nhe']['physician_groups']:.1f}, private health insurance {b['nhe']['private_payers']:.1f}, "
            f"total {b['nhe']['national_total']:.1f}")

out = "\n".join(lines) + "\n\nDIAGNOSTICS (not checks)\n" + "\n".join(diag) + "\n"
out += f"\n{len(lines) - failed} of {len(lines)} checks passed\n"
if a.checks:
    open(a.checks, "w").write(out)
print(out)
sys.exit(1 if failed else 0)
