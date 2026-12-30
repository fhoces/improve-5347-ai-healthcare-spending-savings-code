# Improvement report: The Potential Impact of Artificial Intelligence on Healthcare Spending

| | |
|---|---|
| Study | The Potential Impact of Artificial Intelligence on Healthcare Spending |
| Authors | Nikhil Sahni, George Stein, Rodney Zemmel and David M. Cutler, 2023 (book chapter 2024) |
| Version used | NBER Working Paper 30857, revised October 2023, https://doi.org/10.3386/w30857. The census scored the 2024 chapter in "The Economics of Artificial Intelligence: Health Care Challenges" (University of Chicago Press), read in the author's own copy; its method section has the same words and the same single printed rate. |
| Census score before | 2 of 6: method described in detail: the savings are added up in stated steps, and the savings rate of each part of the industry rests on the authors' experience; no code or data published |
| Census score after | 3 of 6: the chain of the paper written as code, run on public revenue data and on made-up rates; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 6.01 dollars at API list prices: 2.94 for the searches, the code and its checks and 3.07 for the second check and this repository |

## 1. Summary
The authors estimate that wider use of AI could save 200 to 360 billion dollars a year of US health care spending (2019 dollars), 5 to 10 percent of the total, and published no code or data. This repository writes their calculation as code: revenue of each part of the industry from public National Health Expenditure data, less profits, split into cost categories, times a savings rate for each area of AI use, net of the cost of running AI, summed and scaled to public payers and other sites of care. The savings rates, the cost of running AI and two of the profit figures are not printed, so the code runs on made-up values and gives no estimate: the new score means the method is now code that can be run and tested, not that the result was reproduced.

## 2. What the authors published
The paper and its 2024 chapter. No code, data, workbook or appendix. Places searched before this improvement, on 24 December 2026: the NBER pages of the paper and of the chapter (the paper offers only its PDF and an earlier version; the chapter page offers the PDF and a published comment), the author's page at Harvard (the chapter PDF only), the publisher's page, the McKinsey report the paper cites for its cost ratios (no AI savings factors), a 2026 article of a similar title (abstract only open), GitHub, Zenodo, Hugging Face, OSF, Harvard Dataverse, openICPSR and Crossref. Searched again on 29 December 2026: GitHub repositories (no result) and DataCite (no candidate).

## 3. What was improved
`code/` holds the chain of Section III (pages 18 to 20) as small functions, one per step, and a script that runs it from the inputs to the totals by group and overall.

The list of areas of AI use ("domains") of each part of the industry, which of them act mainly on administrative costs, and the two areas the authors leave out, are read at run time from the paper's own text or PDF, not typed into the code.

Every choice the paper leaves open is a named switch in `code/settings.json`, with its page. Every value the authors did not print has a made-up stand-in, marked MADE UP in the settings and in every output file.

`test/` holds the checks: a small example computed by hand, rules every run must obey, checks of single steps against the numbers the paper prints for that step, and four planted errors that must make the checks fail.

## 4. How it was checked
- A hand-computed example of every step (14 checks): passed.
- Rules of the full run (25 checks): low end below high end in every group; net savings below gross savings; cost categories add up to total costs; each area counts each cost category once; public payers and other sites follow the printed ratios, at the low and the high end; the total is the sum of the five groups. All passed.
- The whole run against a second chain written apart from `code/` at the second check, with its own reader of the CMS file (14 checks: four lines of the CMS file, and the low and high end of each of the five groups). All passed.
- Steps on printed values (6 checks, within 4 percent): hospital revenue less profit gives the printed hospital costs (1,096 billion); the three hospital cost categories add to it (these two check the typing of the printed inputs, not the code); 45 percent of the printed private payer costs gives 510.75 against 511 printed; 115 percent of the printed physician group costs gives 817.65 against 817 printed; the current public hospital revenue for 2019 (1,189.3 billion) is within 0.3 percent of the printed 1,192. All passed.
- Seven planted errors, each in a copy of the code: the public payer ratios swapped, gross savings used as net, administrative costs counted again within medical costs, the low and high ends swapped; and, added at the second check because the first four let such errors pass, private insurance read from the wrong block of the CMS file, the borrowed profit margin taken over costs in place of revenue, and the low end of public payers scaled from the wrong total. Each made between two and seventeen checks fail.
- A run from a clean copy, with the paper read from its PDF, gave identical output files.
- The main number (200 to 360 billion) is never compared: with made-up rates any agreement would mean nothing.
- A second check by a new reviewer, on 29 December 2026: a chain written from the paper before reading the code gave the same totals on the same made-up rates, once one choice was aligned (see section 6); it added the checks and planted errors above. No number of the run moved.

Diagnostics, reported and not counted as checks:
- The scaling to other groups can be read as a ratio of savings rates or of dollars. Applied to the printed private payer and physician group totals, the rate reading gives 27 to 37 billion for public payers (30 to 40 printed) and 11.5 to 34.5 for other sites (10 to 30 printed). The dollar reading gives 60 to 82.5 (30 to 40 printed) and exactly 10 to 30 (10 to 30 printed). Neither reading gives both printed ranges. The code keeps the rate reading, chosen before any run.

## 5. What it does not do
It does not reproduce or check the estimate of 200 to 360 billion dollars. The code runs from end to end; the totals it prints rest on made-up values, are not an estimate of anything and must not be cited. The savings rate of each area, the cost of running AI and the profit data of physician groups and private payers belong to the authors' experience or to a private data set, and none of them is rebuilt. Nonfinancial benefits and one-time costs are left out, as in the paper.

## 6. Choices the paper does not state
All in `out/choices.tsv`, with defaults and pages. Those that matter most:
- The release of the National Health Expenditure data: the code uses the current CMS release (15 December 2026), not the release the authors used. CMS no longer serves the older releases, and the 2019 values have been revised since. The current 2019 hospital revenue (1,189.3 billion) is 0.2 percent below the printed 1,192.
- Private payer revenue: the private health insurance line of total spending (premiums).
- The scaling of public payers and other sites: as a ratio of the savings rate on the scaled costs.
- Low and high ends: sums of the low ends and of the high ends of every area. The printed total equals the sum of the printed group ends.
- The consumer area left out of physician groups as well as hospitals.
- Areas acting on medical costs act on all medical dollars of their group, except quality and safety in hospitals, which acts on labor (page 20). The paper says this of hospitals only, so quality and safety of physician groups acts on all their medical costs. With this choice the made-up split of physician groups' medical costs into labor and nonlabor changes no total.

## 7. How to get the data
- National Health Expenditure data, Centers for Medicare and Medicaid Services: public, no sign-in. File "national-health-expenditures-type-service-source-funds-cy-1960-2025.zip" (238,525 bytes, release of 15 December 2026) from the Historical page of the NHE data at cms.gov. Address and sha256 in `inputs/SOURCES.tsv`.
- The paper: the PDF of NBER Working Paper 30857 or of the 2024 chapter, from NBER or the author's page. The code reads the list of areas from it.
- The printed inputs, typed from the paper with their pages: `inputs/printed_inputs.tsv`.
- The authors' savings rates, cost of running AI and profit data: not public.

## 8. How to run it
Python 3 (run with 3.11.11); PyMuPDF (run with 1.27.2) only if the paper is given as a PDF; no other package. From the folder `improved/`, with the CMS zip put in `inputs/` (which holds `printed_inputs.tsv`):

`python3 code/run_all.py inputs --paper <the paper's PDF or text>`

It writes `out/result.tsv`, `out/domains.tsv`, `out/standin_rates.tsv`, `out/checks.txt` (59 checks) and `out/planted.txt` (7 planted errors), and stops with a message if an input is missing or a check fails.

## 9. Files
- `code/`: `chain.py` (the steps), `read_inputs.py` (NHE file, printed inputs, the areas from the paper), `make_standins.py` (made-up rates), `run_all.py`, `settings.json` (every switch).
- `test/`: `test_chain.py`, `planted.py`, `printed_targets.tsv` (the printed numbers checks compare against).
- `inputs/`: `printed_inputs.tsv`, `SOURCES.tsv`. The CMS file is not kept here.
- `out/`: the outputs listed above and `choices.tsv`.
- `log/frozen.txt`: the note of every choice, written before the first run of the code, with dated additions (one parenthetical shortened in this public copy, as its last line says).
