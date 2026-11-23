# Churn-risk workflow

What the team does when a commercial client of the fictional Harborline Bank looks likely to leave. "Churn" here means the client moves or closes the relationship. Roles: RM is the relationship manager who owns the client, TL is the RM's team lead, SM is the segment manager, OS is the onboarding specialist, and SVC is the service desk lead.

## Triggers
Start this workflow when any of these is true. The health score is run weekly, and the RM checks the list every Monday.

1. The client's score falls into the red band (below 40).
2. The client is in the yellow band (40 to 69) and the annual review is 90 days away or less. The score output flags these clients with "run churn-risk workflow".
3. Two or more onboarding steps are late at the same time, whatever the score.
4. Any single event on this list, whatever the score: the primary contact leaves, the client files an escalated complaint, a fee dispute stays open past 10 business days, or the client tells anyone at the bank they are talking to another bank.

The score is a prompt to look, not a verdict. Some clients leave for reasons no data shows (an acquisition, a closure), and some quiet clients stay. The RM's judgment decides how hard to push once the workflow starts.

## Actions by day
Day 0 is the day the trigger is noticed.

| Day | Owner | Action |
|-----|-------|--------|
| 0 | RM | Open a churn-risk note in the client record. Write the trigger, the score and band, which components are low, and one line on what the RM thinks is really going on. |
| 0 | RM | Tell the TL. Red accounts and any account with annual relationship revenue above $250,000 also go to the SM. |
| 1 | RM | Check for open service cases, open fee disputes and late onboarding steps, and assign each one an owner and a due date. SVC and OS own the fixes; the RM owns chasing them. |
| 2 | RM | Contact the client by phone, not email. Ask what is and is not working. If the primary contact has left, find the new decision-maker and ask for an introduction. |
| 5 | RM | Send the client a short written summary of what was heard and what the bank will do, with dates. |
| 10 | TL | Review progress with the RM. If fixes are late or the client is still unhappy, move to escalation. |
| 30 | RM | Rerun the score and record the change. Move to "recovered" if the band is back to green or yellow with the cause fixed, or keep the workflow open and set the next review date. |

## Escalation
- At day 10 with no improvement, the TL brings in the SM, who joins the next client call.
- If the client has said they are leaving, or the SM judges it likely, the SM may approve a fee concession or a service-level commitment within the bank's normal approval limits. Anything beyond those limits goes to the head of commercial banking.
- A complaint that touches money moved in error, or any regulatory complaint, goes to compliance the same day, separate from the retention effort.

## Recording the outcome
Close the churn-risk note within five business days of the outcome, with one of three codes:
- **Saved:** the client stayed after the workflow. Record what changed, any concession made and its cost, and the new review date.
- **Lost:** the client left. Record the date, the stated reason, the destination bank if known, and whether the bank could have acted earlier (for example, how many days passed between the first warning sign and the first contact).
- **Not at risk:** the trigger was a false alarm. Record why, so the pattern can be considered when the score is reviewed.

Each month the TL totals the codes. Saves and losses are counted from the notes, and the score's weights are reviewed against them only with a written reason, never adjusted quietly to make recent results look better.
