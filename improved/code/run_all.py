"""Run the whole chain of Section III of Sahni, Stein, Zemmel and Cutler on public NHE revenue and MADE-UP stand-ins.

Usage: python3 code/run_all.py <inputs folder> [--paper <paper text file>] [--out <out folder>]

<inputs folder> holds nhe2025.zip (CMS), printed_inputs.tsv and, by default, paper.txt (the text of the paper, made by the
user from the PDF, for example with `pdftotext -layout`). The result is NOT an estimate of AI savings: the savings rates,
the expense to run AI and two EBIT values are made up, because the authors did not print them.
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chain  # noqa: E402
import read_inputs as ri  # noqa: E402
import make_standins as ms  # noqa: E402


def need(path):
    if not os.path.exists(path):
        raise SystemExit(f"missing input: {os.path.basename(path)} (see inputs/SOURCES.tsv and the README)")
    return path


def build(inputs, paper, settings):
    st = settings["standins"]
    nhe = ri.read_nhe(need(os.path.join(inputs, "nhe2025.zip")), settings["nhe_year"], settings["nhe_lines"],
                      settings["phi_line"])
    pr = ri.read_printed(need(os.path.join(inputs, "printed_inputs.tsv")))
    lists, admin, excluded = ri.read_domains(need(paper))

    revenue = {"hospitals": nhe["hospitals"], "physician_groups": nhe["physician_groups"],
               "private_payers": nhe["private_payers"]}
    if settings["hospital_revenue_source"] == "printed":
        revenue["hospitals"] = pr["hospital_revenue_printed"]
    if st["ebit_rule"] != "hospital_ratio":
        raise SystemExit("unknown ebit_rule")
    margin = pr["hospital_ebit"] / pr["hospital_revenue_printed"]  # MADE UP for the two other groups (borrowed)
    ebit = {"hospitals": pr["hospital_ebit"], "physician_groups": margin * revenue["physician_groups"],
            "private_payers": margin * revenue["private_payers"]}
    costs = {g: chain.total_costs(revenue[g], ebit[g]) for g in revenue}

    h_tot = pr["hospital_admin"] + pr["hospital_med_labor"] + pr["hospital_med_nonlabor"]
    h_med = pr["hospital_med_labor"] + pr["hospital_med_nonlabor"]
    labor_med = pr["hospital_med_labor"] / h_med  # MADE UP for physician groups (borrowed)
    pa = pr["physician_admin_share"]
    shares = {
        "hospitals": {"admin": pr["hospital_admin"] / h_tot, "med_labor": pr["hospital_med_labor"] / h_tot,
                      "med_nonlabor": pr["hospital_med_nonlabor"] / h_tot},
        "physician_groups": {"admin": pa, "med_labor": (1 - pa) * labor_med, "med_nonlabor": (1 - pa) * (1 - labor_med)},
        "private_payers": {"admin": pr["payer_admin_share"], "medical": 1 - pr["payer_admin_share"]},
    }
    cats = {g: chain.split_costs(costs[g], shares[g]) for g in costs}

    # Domains kept: the excluded ones (footnotes 3 and 4) leave the groups that list them.
    kept = {}
    for g, ds in lists.items():
        drop = set(excluded)
        if g == "physician_groups" and not settings["exclude_consumer_physicians"]:
            drop.discard("consumer")
        kept[g] = [(d, "admin" if d in admin[g] else "medical") for d in ds if d not in drop]

    rates = ms.make_rates({g: [d for d, _ in kept[g]] for g in kept}, st)
    return dict(nhe=nhe, pr=pr, revenue=revenue, ebit=ebit, costs=costs, cats=cats, kept=kept, rates=rates,
                excluded=excluded)


def run(b, settings):
    st = settings["standins"]
    pr = b["pr"]
    labor_only = pr.get("labor_only_domain", set())
    rates = {}
    for r in b["rates"]:
        rates.setdefault(r["group"], {})[r["domain"]] = (r["gross_low"], r["gross_high"])
    res = {}
    for g in ("hospitals", "physician_groups", "private_payers"):
        res[g] = chain.size_group(g, b["cats"][g], b["kept"][g], rates[g], st["expense_share_of_gross"], labor_only,
                                  settings["medical_alignment"])
    c_pub, s_pub = chain.scale_group(b["costs"]["private_payers"], (res["private_payers"]["low"],
                                     res["private_payers"]["high"]), pr["public_cost_ratio"],
                                     pr["public_savings_ratio"], settings["scale_reading"])
    c_oth, s_oth = chain.scale_group(b["costs"]["physician_groups"], (res["physician_groups"]["low"],
                                     res["physician_groups"]["high"]), pr["other_cost_ratio"],
                                     pr["other_savings_ratio"], settings["scale_reading"])
    groups = {g: (res[g]["low"], res[g]["high"]) for g in res}
    groups["public_payers"] = s_pub
    groups["other_sites"] = s_oth
    costs = dict(b["costs"], public_payers=c_pub, other_sites=c_oth)
    total = chain.combine(groups, settings["ends_rule"])
    return res, groups, costs, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--paper", default=None)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "out"))
    ap.add_argument("--settings", default=os.path.join(HERE, "settings.json"))
    a = ap.parse_args()
    settings = json.load(open(a.settings))
    paper = a.paper or os.path.join(a.inputs, "paper.txt")
    os.makedirs(a.out, exist_ok=True)

    b = build(a.inputs, paper, settings)
    ms.write_rates(b["rates"], os.path.join(a.out, "standin_rates.tsv"))
    res, groups, costs, total = run(b, settings)
    nat = b["nhe"]["national_total"]

    with open(os.path.join(a.out, "result.tsv"), "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["group", "revenue_nhe", "ebit", "total_costs", "net_low", "net_high", "pct_costs_low",
                    "pct_costs_high", "mark"])
        for g in ("private_payers", "hospitals", "physician_groups", "public_payers", "other_sites"):
            rev = b["revenue"].get(g, "")
            eb = b["ebit"].get(g, "")
            lo, hi = groups[g]
            w.writerow([g, f"{rev:.1f}" if rev != "" else "", f"{eb:.1f}" if eb != "" else "", f"{costs[g]:.1f}",
                        f"{lo:.1f}", f"{hi:.1f}", f"{100*lo/costs[g]:.1f}", f"{100*hi/costs[g]:.1f}",
                        "MADE-UP RATES: not an estimate"])
        w.writerow(["total", "", "", f"{sum(costs.values()):.1f}", f"{total[0]:.1f}", f"{total[1]:.1f}",
                    f"{100*total[0]/nat:.1f}", f"{100*total[1]/nat:.1f}",
                    "MADE-UP RATES: not an estimate; percent of total NHE 2019"])
    with open(os.path.join(a.out, "domains.tsv"), "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["group", "domain", "lean", "net_low", "net_high", "mark"])
        for g in res:
            lean = dict(b["kept"][g])
            for d, (lo, hi) in res[g]["by_domain"].items():
                w.writerow([g, d, lean[d], f"{lo:.2f}", f"{hi:.2f}", "MADE-UP RATES"])
    print(f"total net savings with MADE-UP rates: {total[0]:.1f} to {total[1]:.1f} billion "
          f"({100*total[0]/nat:.1f} to {100*total[1]/nat:.1f} percent of NHE 2019 = {nat:.1f} billion). Not an estimate.")

    # The checks and the planted errors (test/), written to the out folder.
    import subprocess
    test = os.path.join(os.path.dirname(HERE), "test")
    extra = ["--paper", os.path.abspath(paper)]
    r1 = subprocess.run([sys.executable, "-I", os.path.join(test, "test_chain.py"), os.path.abspath(a.inputs), "--code",
                         HERE, "--checks", os.path.join(a.out, "checks.txt")] + extra, capture_output=True, text=True)
    r2 = subprocess.run([sys.executable, "-I", os.path.join(test, "planted.py"), os.path.abspath(a.inputs)] + extra,
                        capture_output=True, text=True)
    open(os.path.join(a.out, "planted.txt"), "w").write(r2.stdout + r2.stderr)
    print(r1.stdout.strip().splitlines()[-1] if r1.stdout.strip() else r1.stderr)
    n_pl = [ln for ln in r2.stdout.splitlines() if ln.strip()]
    print(f"planted errors: {sum(ln.startswith('caught') for ln in n_pl)} of {len(n_pl)} caught")
    if r1.returncode or r2.returncode:
        raise SystemExit("a check failed or a planted error was not caught: see checks.txt and planted.txt")


if __name__ == "__main__":
    main()
