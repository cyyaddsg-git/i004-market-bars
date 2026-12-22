# Weekly tidy (Saturday, after the 07:08 review; the market is shut until Monday 22:30 SGT)

Keeps the rules, the state and the chat healthy (o-maint). No question to YY.

0. `python3 tools/health.py brief`. Follow it.
1. Rules: merge active rules in state/rules.json that say the same thing; move any rule YY replaced this week to
   "retired" with its dead phrases; `python3 tools/health.py sync`.
2. Check that Apex matches: rules.json pinned box, the Rule book cards (d-rulebook), Today's actions vs
   state/now.json calls. Fix and publish what differs.
3. Job steps: compare each ops/*.md with what the jobs actually did this week (their chat lines, Apex rows); fix the
   steps that were skipped or wrong. Job prompts stay one-line pointers to these files.
4. Lessons: if a lesson repeated this week, its fix did not work: change the rule or the job step, not the note.
5. State: drop finished agenda and pending items from state/now.json.
6. `python3 tools/health.py check` must print "health: OK". Commit and push on the working branch.
7. If YY's Mac is connected (jerrykid folder): do the "pending" Mac items in state/now.json.
8. Last chat line to YY: "Weekly tidy done · clear the chat now (type /clear here, not a new chat)".
