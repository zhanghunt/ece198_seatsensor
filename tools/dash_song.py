"""Original chiptune for the Dash level ("Stand Up Stomp").
Monophonic, for the buzzer. Lengths are 16th notes (110 ms each = one block
of level scroll), so bars line up with the level: 1 bar = 16 blocks.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))

N = {"R": 0}
names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
for octv in range(3, 8):
    for i, n in enumerate(names):
        N[f"{n}{octv}"] = 12 * (octv + 1) + i

def bar(s):
    out = []
    for tok in s.split():
        n, l = tok.split(":")
        out.append((N[n], int(l)))
    assert sum(l for _, l in out) == 16, (s, sum(l for _, l in out))
    return out

intro = [
    "A4:2 A5:2 A4:2 A5:2 A4:2 A5:2 A4:2 A5:2",
    "F4:2 F5:2 F4:2 F5:2 G4:2 G5:2 G4:2 G5:2",
]
A = [
    "E5:2 A5:2 E5:2 C5:2 D5:2 E5:2 C5:2 A4:2",
    "F5:3 E5:1 C5:2 A4:2 C5:4 A4:2 C5:2",
    "G5:2 E5:2 G5:2 C6:2 B5:2 G5:2 E5:2 D5:2",
    "D5:4 B4:2 D5:2 G5:6 R:2",
    "E5:2 A5:2 E5:2 C5:2 D5:2 E5:2 C5:2 A4:2",
    "F5:2 A5:2 C6:4 A5:2 F5:2 A5:4",
    "B5:2 G5:2 D5:2 G5:2 B5:4 D6:4",
    "E6:6 D6:2 C6:2 B5:2 A5:4",
]
Bsec = [
    "A5:1 A5:1 C6:2 A5:2 F5:2 A5:1 A5:1 C6:2 D6:2 C6:2",
    "B5:1 B5:1 D6:2 B5:2 G5:2 B5:1 B5:1 D6:2 E6:2 D6:2",
    "G5:2 E5:2 B5:2 G5:2 E6:4 D6:2 B5:2",
    "C6:2 B5:2 A5:2 E5:2 A5:8",
    "A5:1 A5:1 C6:2 A5:2 F5:2 A5:1 A5:1 C6:2 D6:2 C6:2",
    "B5:1 B5:1 D6:2 B5:2 G5:2 B5:1 B5:1 D6:2 E6:2 D6:2",
    "G5:2 B5:2 E6:2 G6:2 E6:2 D6:2 B5:2 G#5:2",
    "A5:4 E5:2 A5:2 C6:2 E6:2 A6:4",
]
outro = [
    "A5:4 E5:4 C5:4 A4:4",
    "A5:8 R:8",
]
SONG = []
for section in (intro, A, Bsec, A, outro):
    for b in section:
        SONG += bar(b)
CRASH = [(N["E5"], 1), (N["C5"], 1), (N["A4"], 1), (N["E4"], 3)]
WIN = [(N["C5"], 1), (N["E5"], 1), (N["G5"], 1), (N["C6"], 2), (N["G5"], 1), (N["C6"], 6)]

def c_table(name, seq):
    rows, row = [f"const Note {name}[] = {{"], []
    for m, l in seq:
        row.append(f"{{{m},{l}}}")
        if len(row) == 12:
            rows.append("  " + ",".join(row) + ","); row = []
    if row: rows.append("  " + ",".join(row) + ",")
    rows.append("};")
    return "\n".join(rows)

def js_table(name, seq):
    rows, row = [f"const {name} = ["], []
    for m, l in seq:
        row.append(f"[{m},{l}]")
        if len(row) == 16:
            rows.append("  " + ",".join(row) + ","); row = []
    if row: rows.append("  " + ",".join(row) + ",")
    rows.append("];")
    return "\n".join(rows)

if __name__ == "__main__":
    total = sum(l for _, l in SONG)
    print(f"{len(SONG)} notes, {total} sixteenths = {total * 0.110:.1f} s, {total // 16} bars")
    open(os.path.join(HERE, "song_c.txt"), "w").write("\n".join(c_table(n, s) for n, s in (("DASH_SONG", SONG), ("DASH_CRASH", CRASH), ("DASH_WIN", WIN))))
    open(os.path.join(HERE, "song_js.txt"), "w").write("\n".join(js_table(n, s) for n, s in (("DASH_SONG", SONG), ("DASH_CRASH", CRASH), ("DASH_WIN", WIN))))
