# Search Comparison (2026-12-27 10:57)

Embedding model: gemini-embedding-001

| Search | Cutoff | Policy words | Reworded | Not covered | Right policy first | Total correct |
|---|---|---|---|---|---|---|
| Keyword, original cutoff | 0.05 | 6/6 | 1/9 | 2/5 | 7/15 | 9/20 |
| Keyword, tuned cutoff | 0.214 | 5/6 | 0/9 | 4/5 | 5/15 | 9/20 |
| Semantic, tuned cutoff | 0.621 | 6/6 | 6/9 | 5/5 | 10/15 | 17/20 |

A covered question is correct when the right section is in the top 3 results above the cutoff. A question the policies don't cover is correct when nothing comes back.

Cutoffs were chosen with 12 separate practice questions.

## Every test question

| Question | Should find | Keyword (tuned) | Semantic (tuned) |
|---|---|---|---|
| How should withdrawal requests be confirmed? | Withdrawals | **MISS**: nothing | PASS: Withdrawals 0.756, Response Times 0.673, Preferences 0.652 |
| How is AI usage being implemented to assist with client information processing? | Approved Use | PASS: Approved Use 0.284 | PASS: Human Review 0.739, Approved Use 0.712, Preferences 0.672 |
| Who reviews an AI-generated client summary? | Human Review | PASS: Human Review 0.478 | PASS: Human Review 0.82, Approved Use 0.692, Before the Meeting 0.686 |
| When do I need to send the agenda before the meeting? | Before the Meeting | PASS: Before the Meeting 0.252 | PASS: Before the Meeting 0.637, After the Meeting 0.626 |
| How do I report a suspected data exposure? | Reporting | PASS: Reporting 0.458 | PASS: Reporting 0.689 |
| Where do I record a preferred contact method? | Preferences | PASS: Preferences 0.391 | PASS: Preferences 0.708 |
| Someone left me a voicemail yesterday. Am I late? | Response Times | **MISS**: nothing | **MISS**: nothing |
| Is it fine to email the bot's write-up straight to the customer? | Human Review | **MISS**: nothing | PASS: Human Review 0.685, Reporting 0.674, Preferences 0.66 |
| How much personal information can I bring up with regards to clients' personal situation? | During the Meeting | **MISS**: nothing | PASS: Preferences 0.721, During the Meeting 0.669, Before the Meeting 0.66 |
| The husband wants to hear about his wife's balances. What do I need first? | Preferences | **MISS**: nothing | PASS: Preferences 0.671, During the Meeting 0.641, Before the Meeting 0.64 |
| I believe there was a leak of private information, what do I do now? | Reporting | **MISS**: nothing | **MISS**: nothing |
| Who keeps track of the to-dos once everyone goes home? | After the Meeting | **MISS**: nothing | PASS: After the Meeting 0.693, During the Meeting 0.631, Before the Meeting 0.627 |
| Do I need to let clients know before moving money out? | Withdrawals | **MISS**: nothing | PASS: Withdrawals 0.705, Preferences 0.67, Response Times 0.668 |
| How do I make sure the right people inherit the account? | Before the Meeting | **MISS**: nothing | **MISS**: nothing |
| Using real client information as testing material, am I allowed to try it on a new assistant? | Approved Use | **MISS**: nothing | PASS: Approved Use 0.722, Human Review 0.694, Preferences 0.674 |
| What is the daily dress code? | nothing | PASS: nothing | PASS: nothing |
| How do I enroll in the company health plan? | nothing | PASS: nothing | PASS: nothing |
| Which printer should I use on the second floor? | nothing | **MISS**: Approved Use 0.218 | PASS: nothing |
| Who won the office fantasy football league? | nothing | PASS: nothing | PASS: nothing |
| How do I request a new laptop? | nothing | PASS: nothing | PASS: nothing |
