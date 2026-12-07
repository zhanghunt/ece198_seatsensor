"""Dash level designer + verifier.

Models the sketch's fixed-point physics exactly (integers, 1/16 px), then
searches every tap timing to prove the level can be beaten and to measure
how many frames of leeway each jump has (a tap up to BUFFER frames before
landing counts). With --emit it also writes level_c.txt / level_js.txt for
pasting into seat_sensor.ino and the simulator.

    python3 tools/dash_level.py [--emit]
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys

# ---- constants shared with the sketch ----
SUB = 16                      # 1/16 px
CUBE_SX, CUBE = 24, 10
GROUND = 120                  # top row of the ground line
SPEED = 3                     # px per frame
BLOCK = 10
GRAV, JUMP, MAX_FALL = 14, -112, 160
SNAP = 6                      # px: land on a block if no deeper than this
BUFFER = 3                    # frames a tap waits for the ground
SPIKE_HIT = (3, 7, 4, 10)     # x0, x1, y0, y1 inside the 10x10 spike
LEVEL_END = 440               # blocks

S, B = 0, 1   # types

def spike(x, y=0): return (x, y, S, 1, 1)
def block(x, w=1, h=1, y=0): return (x, y, B, w, h)

L = []
def add(*o): L.extend(o)

# Intro (bars 1-2): warm up
add(spike(16), spike(28))
# A section (bars 3-10)
add(spike(36), spike(44), spike(52), spike(53))
add(block(60, 4))
add(spike(72), spike(80), spike(81))
add(block(88, 6), spike(92, 1))
add(block(102, 2), block(104, 2, 2), block(106, 3, 3))
add(spike(109), spike(110), spike(111), spike(112))
add(spike(120), spike(124), spike(125))
add(block(132, 3), spike(135), spike(136), block(137, 3))
add(spike(146), spike(150), spike(151), spike(156))
# B section (bars 11-18): harder
add(spike(164), spike(165), spike(172), spike(173), spike(174))
add(spike(182), spike(186), spike(187))
add(block(194, 8), spike(198, 1), spike(202), spike(203))
add(spike(212), spike(213), spike(214))
add(spike(222), spike(226))
add(block(232, 2), block(234, 12, 2), spike(240, 2))
add(spike(246), spike(247), spike(248), spike(249))
add(spike(256), spike(257), spike(258))
add(block(266, 2), block(268, 2, 2), block(270, 4, 3))
add(spike(274), spike(275), spike(276), spike(277))
add(spike(284), spike(285))
# A' section (bars 19-26)
add(spike(294), spike(298), spike(299))
add(spike(306), spike(307), spike(308))
add(block(316, 8), spike(320, 1), spike(324), spike(325))
add(spike(334), spike(338), spike(342), spike(343), spike(344))
add(block(352, 2), block(354, 2, 2), block(356, 4, 3))
add(spike(360), spike(361), spike(362), spike(363))
add(spike(370), spike(371), spike(378), spike(382), spike(383), spike(384))
add(spike(392), spike(393), spike(400), spike(404), spike(408), spike(409))
# Outro: clear runway to the end

L.sort()
assert all(0 <= x < LEVEL_END for x, *_ in L)

def boxes(cam):
    for (bx, by, t, w, h) in L:
        sx = CUBE_SX + bx * BLOCK - cam
        if sx >= CUBE_SX + CUBE or sx + w * BLOCK <= CUBE_SX:
            continue
        yield (sx, by, t, w, h)

def step(state, hold):
    """One frame. state = (frame, y, vy, onGround). Returns new state or None (dead)."""
    f, y, vy, og = state
    cam = (f + 1) * SPEED
    if og and hold:
        vy = JUMP
    py = y
    vy += GRAV
    if vy > MAX_FALL: vy = MAX_FALL
    y += vy
    og = False
    if y + CUBE * SUB >= GROUND * SUB:
        y = (GROUND - CUBE) * SUB; vy = 0; og = True
    for (sx, by, t, w, h) in boxes(cam):
        if t != B: continue
        top = (GROUND - (by + h) * BLOCK) * SUB
        bot = (GROUND - by * BLOCK) * SUB
        if y + CUBE * SUB <= top or y >= bot: continue
        if vy >= 0 and py + CUBE * SUB - top <= SNAP * SUB:
            y = top - CUBE * SUB; vy = 0; og = True
        else:
            return None
    for (sx, by, t, w, h) in boxes(cam):
        if t != S: continue
        x0, x1, y0, y1 = SPIKE_HIT
        top = GROUND - (by + 1) * BLOCK
        if sx + x1 <= CUBE_SX or sx + x0 >= CUBE_SX + CUBE: continue
        if (y + CUBE * SUB) <= (top + y0) * SUB or y >= (top + y1) * SUB: continue
        return None
    return (f + 1, y, vy, og)

END_FRAME = (LEVEL_END * BLOCK + SPEED - 1) // SPEED

def solve():
    start = (0, (GROUND - CUBE) * SUB, 0, True)
    # forward reachability
    layers = [{start}]
    for f in range(END_FRAME):
        nxt = set()
        for st in layers[-1]:
            for hold in ((False, True) if st[3] else (False,)):
                n = step(st, hold)
                if n: nxt.add(n)
        if not nxt:
            return f, None
        layers.append(nxt)
    # backward: which states lead to the end
    good = [set() for _ in layers]
    good[-1] = set(layers[-1])
    for f in range(END_FRAME - 1, -1, -1):
        for st in layers[f]:
            for hold in ((False, True) if st[3] else (False,)):
                n = step(st, hold)
                if n and n in good[f + 1]:
                    good[f].add(st); break
    return END_FRAME, good

def windows(good):
    """For the 'never jump unless needed' line, list each required jump and its window."""
    # Walk the latest-possible-jump path: at each grounded frame, wait if waiting still wins.
    st = next(iter(good[0]))
    res = []
    f = 0
    while f < END_FRAME:
        if st[3]:
            wait = step(st, False)
            if wait and wait in good[f + 1]:
                st = wait; f += 1; continue
            # must jump now: measure how early we could have jumped from the same run-up
            res.append(f)
            st = step(st, True)
        else:
            st = step(st, False)
        f += 1
    return res

if __name__ == "__main__":
    f, good = solve()
    if good is None:
        cam = f * SPEED
        print(f"IMPOSSIBLE: everything dies by frame {f} (block {cam / BLOCK:.1f})")
        sys.exit(1)
    print(f"beatable: {END_FRAME} frames ({END_FRAME * 33 / 1000:.1f} s), {len(L)} objects")
    # Worst-case window: along the latest-jump line, the run of consecutive winning jump frames ending at each required jump
    req = windows(good)
    st = next(iter(good[0]))
    # recompute along the waiting line
    line = {}
    s = st
    for fr in range(END_FRAME):
        line[fr] = s
        if s[3]:
            w = step(s, False)
            s = w if (w and w in good[fr + 1]) else step(s, True)
        else:
            s = step(s, False)
    worst = []
    for r in req:
        # how many frames ending at r could we jump from the waiting line (state differs only by time)?
        n = 0
        fr = r
        while fr >= 0 and line[fr][3]:
            j = step(line[fr], True)
            if j and j in good[fr + 1]: n += 1; fr -= 1
            else: break
        if fr >= 0 and not line[fr][3]: n += BUFFER   # a tap just before landing is buffered
        worst.append((r * SPEED / BLOCK, n))
    for blk, n in worst:
        flag = "  <-- tight" if n < 3 else ""
        print(f"  jump near block {blk:6.1f}: {n} frame window{flag}")
    print("min window:", min(n for _, n in worst))

def emit():
    names = {S: "DO_SPIKE", B: "DO_BLOCK"}
    c = ["const DashObj DASH_LEVEL[] = {"]
    row = []
    for (x, y, t, w, h) in L:
        row.append(f"{{{x},{y},{names[t]},{w},{h}}}")
        if len(row) == 6:
            c.append("  " + ", ".join(row) + ","); row = []
    if row: c.append("  " + ", ".join(row) + ",")
    c.append("};")
    j = ["const DASH_LEVEL = ["]
    row = []
    for (x, y, t, w, h) in L:
        row.append(f"[{x},{y},{t},{w},{h}]")
        if len(row) == 8:
            j.append("  " + ", ".join(row) + ","); row = []
    if row: j.append("  " + ", ".join(row) + ",")
    j.append("];")
    return "\n".join(c), "\n".join(j)

if __name__ == "__main__" and "--emit" in sys.argv:
    cc, jj = emit()
    open(os.path.join(HERE, "level_c.txt"), "w").write(cc)
    open(os.path.join(HERE, "level_js.txt"), "w").write(jj)
    print(cc)
