# Record a live Grok Build session that renders a board with the gentui skill.
# Run through demo/record.sh so the scratch directory and trust prompt are prepared.
Output demo/gentui-demo.gif
Set Shell bash
Set FontSize 12
Set Width 1000
Set Height 1090
Set Framerate 20
Set PlaybackSpeed 4
Set TypingSpeed 20ms
Hide
Type "cd /tmp/gentui-demo && clear"
Enter
Sleep 400ms
Type "grok --always-approve --no-memory --no-plan"
Enter
Wait+Screen@20s /trust the contents/
Sleep 500ms
Type "y"
Wait+Screen@20s /Tip:/
Sleep 400ms
Show
Type "Use the gentui skill to render a compact two-column release dashboard at width 80: 3 KPI tiles with sparklines (Revenue $89k +7%, Users 12,450 +18%, Churn 3.1% -0.4%); a signups line chart with target 27 and a Campaign annotation beside a plan-mix donut; a grouped service health table with exactly 3 rows and status, delta, bar, sparkline and badge cells; and a one-line info callout with an action."
Enter
Wait+Screen@90s /Worked for/
Sleep 18s
