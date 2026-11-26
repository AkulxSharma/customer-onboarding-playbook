# Client onboarding and health-score playbook

A small, self-contained set of tools and documents for the first year of a commercial banking relationship: an onboarding checklist, a client health score, a quarterly review template and a churn-risk workflow. The bank, "Harborline Bank", and every client in it are invented.

## Read this first: what the data is and what the test shows
- All 20 clients in `data/accounts.csv` are synthetic. I made them up, and I also made up each client's outcome (stayed or left) and the reason. No real client, employer or person is involved.
- The 20-client check is a sanity test of the scoring logic. It does not show that the score predicts real attrition. The labels and the metrics were written by the same person, so some agreement between them is built in.
- The check did not pass. I set three pass criteria before writing any data. Two passed and one failed. The full result, with every miss, is in `docs/results.md`.
- No claim is made here about hours saved, retention or revenue. There is no real baseline to measure against.

## What is in the repository
| Path | What it is |
|------|-----------|
| `health.py` | Scores each client from 0 to 100 and prints a ranked table. Python standard library only. |
| `tests/test_health.py` | Unit tests and the 20-client check, using `unittest`. |
| `data/accounts.csv` | The 20 synthetic clients, with outcome labels and a written reason for each. |
| `docs/onboarding-checklist.md` | Eight onboarding steps with owner, due day and a done-when line. |
| `docs/qbr-template.md` | Quarterly client review template. |
| `docs/churn-risk-workflow.md` | What to do when a client turns red, or yellow with the annual review inside 90 days. |
| `docs/test-plan.md` | The weights and pass criteria, written before the data existed. |
| `docs/results.md` | The raw result of the check. |

## How to run it
You need Python 3. Nothing else is installed.

```
python3 health.py              # ranked table, most at risk first
python3 health.py --check      # compare scores with the outcome labels
python3 -m unittest discover -s tests -v
```

The test suite reports "OK (expected failures=1)". The expected failure is the criterion that did not pass, and it is marked that way on purpose so the result is visible instead of hidden.

## How the score works
Six components, each scaled to a fraction from 0 to 1 and multiplied by its weight. The weights add up to 100.

| Component | Weight | What it measures |
|-----------|-------:|------------------|
| Product adoption | 30 | Products in active use divided by products agreed at onboarding. |
| Activity | 20 | Half digital banking logins in 30 days (full credit at 20), half payment volume trend (zero credit at minus 50 percent, full credit at plus 10 percent). |
| Onboarding | 20 | Steps done divided by steps due by now, using the due days in the checklist. A new client with nothing due yet gets full credit. |
| Service load | 10 | Starts at 10 and loses 1.5 per service case in 30 days and 3 per escalated complaint in 90 days. |
| Sentiment | 10 | NPS from 0 to 10. A missing NPS counts as a neutral 5 and the client is flagged "NPS missing" so the gap stays visible. |
| Relationship | 10 | Primary contact still active (5), KYC refresh current (3), no open fee disputes (2). |

Bands: green at 70 and above, yellow from 40 to 69.9, red below 40. A yellow client whose annual review is 90 days away or less is flagged for the churn-risk workflow.

The brief for this project suggested SaaS-style columns (seats, logins, late invoices, champion). I remapped them to bank terms: seat adoption became product adoption, logins became digital activity and payment trend, and billing plus champion became the relationship component. The weights, bands, missing-NPS rule and eight onboarding steps stayed as the brief set them.

## How the check was run, and the result
The order of commits is the evidence that I did not tune the weights to the data:

1. `56cfb02` `health.py` with the weights, then `3c1d0ec` `docs/test-plan.md` with the pass criteria, then `430804e` the unit tests. No data existed yet.
2. `e90cffe` `data/accounts.csv`. Each outcome label was written from a stated reason, not from the computed score.
3. `3b37533` `docs/results.md`, the raw result. Nothing in `health.py` changed between step 1 and step 3.

Result on the 20 clients (7 left, 13 stayed):

| Criterion, set in advance | Result | Pass |
|---|---|---|
| At least 80 percent of clients who left scored red or yellow | 5 of 7 (71 percent) | No |
| At least 70 percent of clients who stayed scored green | 12 of 13 (92 percent) | Yes |
| Average score of stayers at least 15 points above leavers | 84.4 against 61.0, a gap of 23.4 | Yes |

Three clients were scored "wrong":
- H-001 left after being acquired and H-005 left because the business closed. Both scored green. The data holds nothing that would warn of either event, and I wrote them that way on purpose to include cases no score can catch. They are the reason criterion 1 failed.
- R-017 looks disengaged but stayed out of loyalty to a local relationship manager. It scored yellow, a false alarm.

I did not change a weight or a data row afterward. If a weight is changed later, the old value, the new value, the reason and the before and after results should be recorded here.

## Limits
- Twenty invented clients cannot validate anything about real client behavior.
- The scaling constants (20 logins for full credit, the payment trend range, the service penalties) are my judgment, not fitted to real data.
- The score uses a single snapshot of each client. It has no memory of trends over time except the payment volume trend.
- This is a teaching and portfolio project. It is not a bank product, it makes no claim of regulatory accuracy, and the KYC and complaint steps are simplified.

## Status
Published on GitHub. The code and documents are final as described above; the 20-client check result is unchanged.
