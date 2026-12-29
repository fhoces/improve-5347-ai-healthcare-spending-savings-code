# Code written from Section III of Sahni, Stein, Zemmel and Cutler (2023)

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md): what was improved, the checks, the choices and how to get the data.

- `code/`: the chain (`chain.py`), the readers of the CMS file, the printed inputs and the paper (`read_inputs.py`), the made-up rates (`make_standins.py`), the driver (`run_all.py`) and every switch with its page (`settings.json`).
- `test/`: a hand-computed example, rules of the full run, a second chain written apart from `code/`, checks of single steps against printed numbers, and seven planted errors.
- `inputs/`: `printed_inputs.tsv` (values as printed, with their page) and `SOURCES.tsv`. Put the CMS zip here.
- `out/`: outputs of the last run; every total rests on made-up rates and is not an estimate.
