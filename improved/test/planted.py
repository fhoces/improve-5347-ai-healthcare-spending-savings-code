"""Plant seven errors, one at a time, in a copy of code/, and show that test_chain.py fails on each.

Usage: python3 test/planted.py <inputs folder> [--paper <paper text>]
Exit code 1 if any planted error passes the tests.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(os.path.dirname(HERE), "code")

PLANTS = [
    ("P1 wrong scaling ratio for public payers (0.75 used for costs, 0.45 for savings)", "run_all.py",
     'pr["public_cost_ratio"],\n                                     pr["public_savings_ratio"]',
     'pr["public_savings_ratio"],\n                                     pr["public_cost_ratio"]'),
    ("P2 gross used as net (expense not subtracted)", "chain.py",
     "return gross * (1.0 - expense_share)", "return gross"),
    ("P3 a cost category counted twice (administrative dollars added again to medical dollars)", "chain.py",
     "return {c: 1.0 for c in meds}", "return dict({c: 1.0 for c in meds}, admin=1.0)"),
    ("P4 low and high ends swapped", "chain.py",
     "    return low, high\n", "    return high, low\n"),
    # Added at the second check (29 December 2026): three errors the four above let pass.
    ("P5 wrong filter: private health insurance read under personal health care in place of total NHE", "read_inputs.py",
     '{"under_total_nhe": "Total National Health Expenditures",', '{"under_total_nhe": "Personal Health Care",'),
    ("P6 wrong weight: the borrowed profit margin taken over hospital costs in place of hospital revenue", "run_all.py",
     'margin = pr["hospital_ebit"] / pr["hospital_revenue_printed"]',
     'margin = pr["hospital_ebit"] / (pr["hospital_revenue_printed"] - pr["hospital_ebit"])'),
    ("P7 wrong key: public payers' low end scaled from the administrative part of private payers' low end", "run_all.py",
     '(res["private_payers"]["low"],', '(res["private_payers"]["admin_low"],'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--paper", default=None)
    a = ap.parse_args()
    bad = 0
    for name, fname, old, new in PLANTS:
        tmp = tempfile.mkdtemp()
        code = os.path.join(tmp, "code")
        shutil.copytree(CODE, code, ignore=shutil.ignore_patterns("__pycache__"))
        p = os.path.join(code, fname)
        s = open(p).read()
        if s.count(old) != 1:
            print(f"NOT PLANTED\t{name}\t(text found {s.count(old)} times)")
            bad += 1
            continue
        open(p, "w").write(s.replace(old, new))
        cmd = [sys.executable, "-I", os.path.join(HERE, "test_chain.py"), os.path.abspath(a.inputs), "--code", code]
        if a.paper:
            cmd += ["--paper", os.path.abspath(a.paper)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        fails = [ln.split("\t")[1] for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
        caught = r.returncode != 0 and fails
        bad += not caught
        print(f"{'caught' if caught else 'NOT CAUGHT'}\t{name}\t{len(fails)} checks failed: {'; '.join(fails[:4])}")
        shutil.rmtree(tmp)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
