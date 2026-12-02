"""Draw each digit in clock.py's SHAPES table as text, and say whether it's right.

Run it with: uv run check_shapes.py
It only reads the table, so it doesn't connect to your machine.
"""

from clock import DOWN, LEFT, RIGHT, SHAPES, UP

# The segment each arm draws when it lies in each direction.
#   1 2      top
#   3 4      upper left, upper right, middle
#   5 6      lower left, lower right, bottom
SEGMENTS = [
    {RIGHT: "top", DOWN: "upper left"},
    {LEFT: "top", DOWN: "upper right"},
    {UP: "upper left", RIGHT: "middle", DOWN: "lower left"},
    {UP: "upper right", LEFT: "middle", DOWN: "lower right"},
    {UP: "lower left", RIGHT: "bottom"},
    {UP: "lower right", LEFT: "bottom"},
]
ALL = {
    "top",
    "upper left",
    "upper right",
    "middle",
    "lower left",
    "lower right",
    "bottom",
}
WANT = {
    "0": ALL - {"middle"},
    "1": {"upper right", "lower right"},
    "2": {"top", "upper right", "middle", "lower left", "bottom"},
    "3": {"top", "upper right", "middle", "lower right", "bottom"},
    "4": {"upper left", "upper right", "middle", "lower right"},
    "5": {"top", "upper left", "middle", "lower right", "bottom"},
    "6": ALL - {"upper right"},
    "7": {"top", "upper right", "lower right"},
    "8": ALL,
    "9": ALL - {"lower left"},
    " ": set(),
}


def draw(segments):
    """Three lines of text, like a digital clock's digit."""
    on = lambda name, ch: ch if name in segments else " "
    return [
        " " + on("top", "_") + " ",
        on("upper left", "|") + on("middle", "_") + on("upper right", "|"),
        on("lower left", "|") + on("bottom", "_") + on("lower right", "|"),
    ]


def check(char, row):
    """The segments a row draws, and a list of problems with it."""
    if len(row) != 6:
        return set(), [f"needs 6 entries, one per arm, and has {len(row)}"]
    drawn, problems = set(), []
    for arm, direction in enumerate(row, start=1):
        if direction is None:
            continue
        segment = SEGMENTS[arm - 1].get(direction)
        if segment is None:
            problems.append(f"arm {arm} points outside the digit")
        elif segment in drawn:
            problems.append(f"two arms draw the {segment} segment")
        else:
            drawn.add(segment)
    if char == "8":
        drawn.add("middle")  # the fill bar draws it
    if not problems and drawn != WANT[char]:
        missing, extra = WANT[char] - drawn, drawn - WANT[char]
        if missing:
            problems.append("missing: " + ", ".join(sorted(missing)))
        if extra:
            problems.append("not part of this digit: " + ", ".join(sorted(extra)))
    return drawn, problems


ok = True
for char in WANT:
    drawn, problems = check(char, SHAPES.get(char, []))
    ok = ok and not problems
    label = "blank" if char == " " else char
    lines = draw(drawn)
    result = "OK" if not problems else "; ".join(problems)
    print(f"{label:>5}  {lines[0]}")
    print(f"       {lines[1]}")
    print(f"       {lines[2]}   {result}")
print(
    "Every digit is right."
    if ok
    else "Fix the rows that aren't OK, then run this again."
)
