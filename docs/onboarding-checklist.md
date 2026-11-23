# Client onboarding checklist

For a new commercial client of the fictional Harborline Bank. The day numbers count from the onboarding start date, which is the day the client signs the account agreement. `health.py` uses these same due days (5, 7, 10, 14, 21, 30, 45, 90) to decide how many steps should be finished at any point.

Owners are roles, not people: RM is the relationship manager, OS is the onboarding specialist, KYC is the compliance analyst who handles identity checks, and TOPS is treasury operations.

| # | Step | Owner | Due day | Done when |
|---|------|-------|---------|-----------|
| 1 | Kickoff call | RM | 5 | The client's goals, primary contact and a named backup contact are written in the client record, and the client has the onboarding timeline in writing. |
| 2 | Identity and ownership checks | KYC | 7 | Business registration, beneficial owners and authorized signers are verified, and the KYC file is marked complete with its next refresh date. |
| 3 | Accounts opened and signers set | OS | 10 | Every agreed account exists, has been funded with a first deposit, and has signers and limits that match the signed agreement. |
| 4 | Online banking enrolled | OS | 14 | The client's administrator and at least two other users have logged in once, and the administrator can add and remove users without help. |
| 5 | Payments set up and tested | TOPS | 21 | ACH and wire templates the client asked for exist, and one test payment has been sent and received without an exception. |
| 6 | Remaining products live | OS | 30 | Each other product on the agreement (cards, lockbox, merchant services and so on) is active, and the 30-day check call with the client has happened. |
| 7 | Service check-in | RM | 45 | The RM has compared actual use with the agreement, logged any open service issues, and either closed them or assigned an owner and a date. |
| 8 | Ninety-day review and handoff | RM | 90 | The 90-day review meeting is held, the first quarterly client review is on the calendar, and the client is moved from onboarding to steady-state coverage. |

## When a step slips
- A step counts as late the day after its due date. The health score shows the client as behind on onboarding.
- If step 2 or step 3 is late, the RM tells the client the same day and gives a new date. These two block everything after them.
- Two or more late steps at once trigger the red-account actions in `churn-risk-workflow.md`, even if the overall score is still yellow or green.
- Moving a due date requires the owner to write the reason in the client record. Quietly marking a step done early to clear the flag is not allowed; the done-when line is the test.
