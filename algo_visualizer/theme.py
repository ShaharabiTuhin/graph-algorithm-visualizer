"""
theme.py - the chalkboard look.

This app deliberately does NOT look like the other projects in the
series. Those are web dashboards; this one is a classroom tool, so it
gets a dark chalkboard board, chalk-white text and neon node colours
that stay readable from the back of a room.

Fonts use families that exist on Windows, macOS and Linux alike
(Helvetica / Courier). Naming a Windows-only font here is what made
v1 render with broken metrics on a Mac.
"""

BOARD_BG = "#12262b"        # chalkboard
PANEL_BG = "#0d1b1f"        # darker surround
PANEL_EDGE = "#234046"
TEXT = "#e8f1f2"            # chalk white
TEXT_DIM = "#8fb0b5"
ACCENT = "#ffd166"          # chalk yellow, used for buttons/highlights

NODE_DEFAULT = "#1d3a40"
NODE_OUTLINE = "#7fd1c0"
NODE_FRONTIER = "#ffd166"   # in queue / on stack
NODE_CURRENT = "#ef8354"    # being visited right now
NODE_VISITED = "#43aa8b"    # finished
NODE_START = "#f9c74f"

EDGE = "#5e7f86"
EDGE_ACTIVE = "#ffd166"

FONT_TITLE = ("Helvetica", 15, "bold")
FONT_NORMAL = ("Helvetica", 10)
FONT_SMALL = ("Helvetica", 9)
FONT_NODE = ("Helvetica", 11, "bold")
FONT_MONO = ("Courier", 10)

NODE_RADIUS = 20
CANVAS_W = 700
CANVAS_H = 500
