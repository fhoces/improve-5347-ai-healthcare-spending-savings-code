"""Readers: the NHE file of CMS, the printed inputs, and the domain lists from the paper's own text."""
import csv
import io
import re
import zipfile


def read_nhe(zip_path, year, lines, phi_line="under_total_nhe"):
    """2019 values (billions) of the named lines of NHE20xx.csv inside the CMS zip."""
    z = zipfile.ZipFile(zip_path)
    name = [n for n in z.namelist() if n.lower().endswith(".csv")]
    if len(name) != 1:
        raise SystemExit(f"expected one csv in {zip_path}, found {name}")
    rows = list(csv.reader(io.StringIO(z.read(name[0]).decode("latin-1"))))
    hdr = next(r for r in rows if r and r[0].startswith("Expenditure Amount"))
    col = hdr.index(year)
    # Top-level lines start without spaces; the Private Health Insurance line is indented under its section.
    section, found = None, {}
    for r in rows:
        if not r or not r[0].strip():
            continue
        label = r[0]
        if not label.startswith(" "):
            section = label.strip()
        val = r[col].replace(",", "").strip() if len(r) > col else ""
        for key, want in lines.items():
            if label.strip() != want:
                continue
            if key == "private_payers":
                need = {"under_total_nhe": "Total National Health Expenditures",
                        "under_personal_health_care": "Personal Health Care"}[phi_line]
                if section != need:
                    continue
            if key not in found and val:
                found[key] = float(val) / 1000.0
    missing = set(lines) - set(found)
    if missing:
        raise SystemExit(f"NHE lines not found: {sorted(missing)}")
    return found


def read_printed(path):
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            v = r["value"]
            try:
                out[r["name"]] = float(v)
            except ValueError:
                out.setdefault(r["name"], set()).add(v)
    return out


def _flat(text):
    text = text.replace("\u200b", "")
    text = re.sub(r"=== PAGE \d+ ===\s*\d*", " ", text)
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1-\2", text)
    return re.sub(r"\s+", " ", text)


def _split_list(s):
    # Items are separated by commas; the last one starts with "and" (names such as "quality and safety" keep theirs).
    items = [x.strip() for x in s.strip().split(",") if x.strip()]
    return [re.sub(r"^and ", "", x).lower() for x in items]


def read_domains(paper_text_path):
    """Domain lists, the domains that lean to administrative costs, and the excluded domains, from the paper's text."""
    if paper_text_path.lower().endswith(".pdf"):
        import fitz  # PyMuPDF: the text of the paper's PDF, read at run time
        with fitz.open(paper_text_path) as doc:
            raw = "\n".join(page.get_text() for page in doc)
    else:
        raw = open(paper_text_path, encoding="utf-8", errors="replace").read()
    t = _flat(raw)
    hosp = re.search(r"emerging in nine domains: (.+?) \(Figure 2\)", t)
    payer = re.search(r"emerging in six domains for private payers: (.+?) \(Figure 4\)", t)
    same = re.search(r"same nine domains as hospitals", t)
    adm_h = re.search(r"Five domains have a greater impact on administrative costs \w+ \w+ \w+ \w+: (.+?)\.", t)
    adm_p = re.search(r"five of the domains have a greater impact \w+ \w+ \w+ \w+ \w+ \w+ \w+: (.+?)\.", t)
    adm_y = re.search(r"Three domains have more impact on administrative costs \w+ \w+ \w+ \w+: (.+?)\.", t)
    excl = re.findall(r"\d The ([a-z ]+?) domain is not included in our estimates", t)
    if not all([hosp, payer, same, adm_h, adm_p, adm_y]) or len(excl) != 2:
        raise SystemExit("the domain sentences of Section II were not found in the paper's text")
    lists = {"hospitals": _split_list(hosp.group(1)), "physician_groups": _split_list(hosp.group(1)),
             "private_payers": _split_list(payer.group(1))}
    admin = {"hospitals": set(_split_list(adm_h.group(1))), "physician_groups": set(_split_list(adm_p.group(1))),
             "private_payers": set(_split_list(adm_y.group(1)))}
    if len(lists["hospitals"]) != 9 or len(lists["private_payers"]) != 6:
        raise SystemExit(f"domain counts differ from the text: {lists}")
    for g in lists:
        if not admin[g] <= set(lists[g]):
            raise SystemExit(f"administrative domains of {g} not in its list")
    return lists, admin, [e.strip().lower() for e in excl]
