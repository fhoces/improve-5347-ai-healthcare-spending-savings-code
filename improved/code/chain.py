"""The chain of Section III of the paper (pp. 18 to 20), as pure functions.

Groups sized by domain: hospitals, physician groups, private payers. Groups scaled by ratio: public payers (from private
payers) and other sites of care (from physician groups). Every value is in billions of 2019 dollars; rates are shares.
"""

LOW, HIGH = 0, 1
MED_SPLIT = {"hospitals": ("med_labor", "med_nonlabor"), "physician_groups": ("med_labor", "med_nonlabor"),
             "private_payers": ("medical",)}


def total_costs(revenue, ebit):
    """Step 2 (p. 18): revenue less EBIT."""
    return revenue - ebit


def split_costs(total, shares):
    """Step 3 (p. 18): split total costs by shares of the categories; the shares must add to one."""
    s = sum(shares.values())
    if abs(s - 1.0) > 1e-9:
        raise ValueError(f"cost shares add to {s}, not 1")
    return {c: total * v for c, v in shares.items()}


def domain_base(group, weights, cats):
    """Dollars a domain acts on: its weights over the cost categories of its group, times their dollars."""
    base = 0.0
    for c, w in weights.items():
        base += w * cats[c]
    return base


def alignment(group, lean, domain, cats, labor_only, rule="proportional"):
    """Step 4 (p. 19): weights of a domain over its group's cost categories."""
    if lean == "admin":
        return {"admin": 1.0}
    if f"{group}:{domain}" in labor_only:
        return {"med_labor": 1.0}
    meds = MED_SPLIT[group]
    if rule != "proportional":
        raise ValueError(f"unknown medical_alignment {rule}")
    # The domain acts on all medical dollars of its group, so its savings fall on labor and nonlabor in proportion
    # to their dollars.
    return {c: 1.0 for c in meds}


def net_rate(gross, expense_share):
    """Step 5 (p. 19): gross savings rate less the expense to run AI, taken as a share of gross savings."""
    return gross * (1.0 - expense_share)


def size_group(group, cats, domains, rates, expense_share, labor_only, rule="proportional"):
    """Step 5: net savings of each domain (net rate x dollars of its categories), summed.

    domains: list of (domain, lean). rates: {domain: (gross_low, gross_high)}.
    Returns {"low", "high", "admin_low", "admin_high", "gross_low", "gross_high", "by_domain"}.
    """
    out = {"low": 0.0, "high": 0.0, "admin_low": 0.0, "admin_high": 0.0, "gross_low": 0.0, "gross_high": 0.0,
           "by_domain": {}}
    for domain, lean in domains:
        w = alignment(group, lean, domain, cats, labor_only, rule)
        base = domain_base(group, w, cats)
        g_lo, g_hi = rates[domain]
        lo = net_rate(g_lo, expense_share) * base
        hi = net_rate(g_hi, expense_share) * base
        out["by_domain"][domain] = (lo, hi)
        out["low"] += lo
        out["high"] += hi
        out["gross_low"] += g_lo * base
        out["gross_high"] += g_hi * base
        if lean == "admin":
            out["admin_low"] += lo
            out["admin_high"] += hi
    return out


def scale_group(src_costs, src_savings, cost_ratio, savings_ratio, reading="rate"):
    """Step 6 (p. 20): a group scaled from another. Returns (costs, (low, high))."""
    costs = cost_ratio * src_costs
    if reading == "rate":
        sav = tuple(savings_ratio * (s / src_costs) * costs for s in src_savings)
    elif reading == "dollars":
        sav = tuple(savings_ratio * s for s in src_savings)
    else:
        raise ValueError(f"unknown scale_reading {reading}")
    return costs, sav


def combine(groups, rule="sum_of_ends"):
    """Step 7: the total over groups. groups: {name: (low, high)}."""
    if rule != "sum_of_ends":
        raise ValueError(f"unknown ends_rule {rule}")
    low = sum(v[LOW] for v in groups.values())
    high = sum(v[HIGH] for v in groups.values())
    return low, high
