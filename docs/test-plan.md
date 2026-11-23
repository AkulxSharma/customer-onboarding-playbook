# Test plan for the client health score

This file was written and committed before any sample client data existed. Its purpose is to fix, in advance, what counts as a pass, so the weights in `health.py` cannot be tuned to flatter the result.

## What the check is and is not
The 20-client check is a sanity test of the scoring logic. The clients and their outcome labels are invented by the author, so the check cannot show that the score predicts real attrition. It can only show that the score orders clients the way the author's own scenarios say they should be ordered, and it can expose logic mistakes.

## Frozen before data
- Weights: product adoption 30, activity 20, onboarding 20, service load 10, sentiment 10, relationship 10.
- Bands: green at 70 and above, yellow from 40 to 69.9, red below 40.
- Missing NPS is scored as a neutral 5 out of 10 and flagged.
- Scaling constants in `health.py` (logins for full credit, payment trend range, service penalties) are as committed in the first commit.

## Pre-registered pass criteria
All three must hold for the check to count as a pass:
1. At least 80 percent of attrited clients score red or yellow (not green).
2. At least 70 percent of retained clients score green.
3. The mean score of retained clients is at least 15 points above the mean score of attrited clients.

## How the sample data will be written
Each client is written as a short scenario with a stated reason for its outcome (for example: acquired by another company, moved the banking relationship over a fee dispute, retained after a successful onboarding). The outcome label comes from that reason, never from the computed score. Some scenarios are deliberately ones a simple score should get wrong, such as a client that leaves for reasons the data cannot see, or a quiet client that stays.

## Reporting rule
The result is reported exactly as computed, with every miss listed by client and reason. If the criteria fail, the README says so. If a weight is changed afterward, the README records the old value, the new value, the reason, and the before and after results.
