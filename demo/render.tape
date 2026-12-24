# Deterministic renderer-only demo. Same frames and bytes on every take.
Output demo/gentui-demo-render.gif
Set Shell bash
Set FontSize 14
Set Width 900
Set Height 940
Set TypingSpeed 25ms
Type "clear"
Enter
Sleep 300ms
Type "python3 plugins/gentui/skills/gentui/scripts/gentui.py render demo/board.json --width 80"
Enter
Sleep 3s
