# Improvement of "The Potential Impact of Artificial Intelligence on Healthcare Spending" (Sahni, Stein, Zemmel and Cutler)

NBER Working Paper 30857 (2023, revised October 2023); also a chapter of "The Economics of Artificial Intelligence: Health Care Challenges" (University of Chicago Press, 2024).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from Section III of the paper by the census project, for the chain that adds up the savings from AI in US health care. The savings rates of the authors are not public, so the code runs on made-up rates and gives no estimate. Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://www.nber.org/papers/w30857 (PDF). The authors published no code and no data for it. Section 2 of the report lists the places searched.
- **National Health Expenditure data** (Centers for Medicare and Medicaid Services, public, no sign-in): https://www.cms.gov/files/zip/national-health-expenditures-type-service-source-funds-cy-1960-2025.zip, release of 15 December 2026 (238,525 bytes; sha256 in `improved/inputs/SOURCES.tsv`). CMS no longer serves the release the authors used.
- **The authors' savings rate of each area of AI use, their cost of running AI, and the profits of physician groups and private payers**: not public (the authors' experience and a private data set of McKinsey).

## Running

Python 3; PyMuPDF only if the paper is given as a PDF. From `improved/`, with the CMS zip in `inputs/`:

    python3 code/run_all.py inputs --paper <the paper's PDF or a text made from it>

It writes the totals by group (made-up rates: not an estimate), the checks (`out/checks.txt`) and the planted errors (`out/planted.txt`), and stops with a message if an input is missing or a check fails.
