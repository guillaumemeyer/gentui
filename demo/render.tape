# Deterministic renderer-only demo. Same frames and bytes on every take.
Output demo/gentui-demo-render.gif
Set Shell bash
Set FontSize 14
Set Width 1050
Set Height 1120
Set TypingSpeed 20ms
Type "clear"
Enter
Sleep 250ms
Type "python3 plugins/gentui/skills/gentui/scripts/gentui.py render demo/board.json --width 88"
Enter
Sleep 3s
Type "clear && python3 plugins/gentui/skills/gentui/scripts/gentui.py render demo/board.json --width 88 --theme ocean"
Enter
Sleep 3s
