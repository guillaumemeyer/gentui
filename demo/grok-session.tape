# Record a live Grok Build session that renders a board with the gentui skill.
# Run through demo/record.sh so the scratch directory and trust prompt are prepared.
Output demo/gentui-demo.gif
Set Shell bash
Set FontSize 14
Set Width 1100
Set Height 820
Set TypingSpeed 15ms
Hide
Type "cd /tmp/gentui-demo && clear"
Enter
Sleep 400ms
Type "grok --always-approve --no-memory --no-plan"
Enter
Wait+Screen@20s /trust the contents/
Type "y"
Wait+Screen@20s /Tip:/
Sleep 400ms
Show
Type "Use the gentui skill to render a release dashboard: tiles for Revenue $89k +7%, Users 12,450 +18%, Churn 3.1% -0.4%; a bar chart of signups Mon 12 Tue 18 Wed 15 Thu 24 Fri 21; and a Mermaid flowchart Input -> gentui -> Text board."
Enter
Wait+Screen@60s /Worked for/
Sleep 4s
