# 20-client check: raw result

Run once, after the weights and the data were both committed and before any change to either. Command: `python3 health.py --check`. The data is synthetic and the labels are the author's own invented outcomes, so this is a sanity check of the scoring logic, not evidence that the score predicts real attrition.

## Numbers
| Measure | Result | Pre-registered threshold | Pass |
|---|---|---|---|
| Attrited clients scored red or yellow | 5 of 7 (71%) | at least 80% | **No** |
| Retained clients scored green | 12 of 13 (92%) | at least 70% | Yes |
| Mean score, retained minus attrited | 84.4 minus 61.0 = 23.4 points | at least 15 | Yes |

Overall: **the check does not pass.** Criterion 1 failed. Weights and data were not changed afterward.

## Ranked output (lowest score first)
| Rank | Client | Score | Band | Outcome |
|---|---|---|---|---|
| 1 | H-004 | 29.5 | red | attrited |
| 2 | H-002 | 41.0 | yellow | attrited |
| 3 | H-007 | 41.2 | yellow | attrited |
| 4 | R-017 | 53.3 | yellow | retained |
| 5 | H-006 | 60.3 | yellow | attrited |
| 6 | H-003 | 69.2 | yellow | attrited |
| 7 | R-012 | 71.3 | green | retained |
| 8 | R-013 | 72.3 | green | retained |
| 9 | R-014 | 77.0 | green | retained |
| 10 | R-016 | 81.2 | green | retained |
| 11 | R-020 | 84.7 | green | retained |
| 12 | R-011 | 87.8 | green | retained |
| 13 | H-005 | 88.0 | green | attrited |
| 14 | R-009 | 89.2 | green | retained |
| 15 | R-019 | 92.2 | green | retained |
| 16 | R-010 | 94.3 | green | retained |
| 17 | R-015 | 97.2 | green | retained |
| 18 | R-018 | 97.8 | green | retained |
| 19 | H-001 | 98.0 | green | attrited |
| 20 | R-008 | 98.7 | green | retained |

## Every miss
- **H-001 (score 98.0, green, attrited).** Acquired by a larger company that banks elsewhere. Nothing in the account data shows an acquisition coming. The score cannot see this, and I do not think a client-level score should be expected to.
- **H-005 (score 88.0, green, attrited).** The business closed for reasons unrelated to the bank. Same kind of miss.
- **R-017 (score 53.3, yellow, retained).** Looks disengaged on paper (4 logins, falling volume, KYC overdue, onboarding behind) but stayed out of loyalty to a local relationship manager. A false alarm.

Both attrited misses were written as scenarios the data cannot reveal. That was deliberate, and it is also why criterion 1 failed: with 7 attrited clients, two such cases put the ceiling at 5 of 7. The author wrote the threshold before the data and did not expect to land under it, so the failure stands.

## What this does and does not show
- It shows the score orders the invented clients sensibly where the data carries a signal: the five attrited clients whose stories involve weak activity, service or onboarding data (H-004, H-002, H-007, H-006, H-003) all sit in the bottom six.
- It does not show the score would catch real attrition. The labels and the metrics were written by the same person, so agreement between them is partly built in.
- The yellow band near renewal worked as intended: H-002, H-003, H-006, H-007 and R-017 all raised the "run churn-risk workflow" flag.
