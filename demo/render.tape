# Deterministic renderer tour. Same frames and bytes on every take.
Output demo/gentui-demo-render.gif
Set Shell bash
Set FontSize 13
Set Width 960
Set Height 1080
Set Framerate 15
Set TypingSpeed 10ms
Type "clear"
Enter
Sleep 250ms
Type "G=plugins/gentui/skills/gentui/scripts/gentui.py"
Enter
Sleep 200ms
Type "python3 $G render demo/board.json --width 80"
Enter
Sleep 3s
Type "clear && python3 $G render demo/board.json --width 80 --theme ocean"
Enter
Sleep 3s
Type "clear && python3 $G mermaid examples/mermaid-sequence.mmd --width 80 --theme ocean"
Enter
Sleep 3s
Type "clear && python3 $G render demo/sales.csv --width 80"
Enter
Sleep 2.5s
Type "python3 $G render demo/sales.csv --width 80 --chart line --x month --y sales --y last_year --title 'Monthly sales' --theme ocean"
Enter
Sleep 3s
