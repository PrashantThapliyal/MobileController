"""Places and routes the boards from design.py, then runs KiCad's design rule check.

The router is a small negotiated-congestion maze router: every net is routed on a 0.1 mm
grid, clashes are made dearer each round, and nets move until nothing clashes.
It is good enough for a first prototype of a slow, simple board. A layout engineer should
redo the USB pair and the power path before volume production.
"""
import heapq
import math
import os
import sys

import numba
import numpy as np
import pcbnew
from matplotlib.path import Path

import design

HERE = os.path.dirname(os.path.abspath(__file__))
FOOTPRINTS = "/usr/share/kicad/footprints"
MM = pcbnew.FromMM
OX, OY = 60.0, 60.0                     # sheet position of the grip's origin
G = 0.1                                 # grid, mm
CLEAR, NARROW, WIDE = 0.15, 0.15, 0.3   # clearance and track widths
VIA, DRILL = 0.5, 0.3
WIDE_NETS = {"+5V", "VBUS_PHONE", "VBUS_CHARGER", "VBUS_IN"}
EDGE = 0.35
HISTORY = 0.6                           # how much dearer a contested cell gets each round
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)


def place(side):
    m = -1 if side == "left" else 1
    board = pcbnew.CreateEmptyBoard()
    settings = board.GetDesignSettings()
    settings.m_TrackMinWidth = MM(0.15)
    settings.m_ViasMinSize = MM(VIA)
    settings.m_MinThroughDrill = MM(DRILL)
    settings.m_MinClearance = MM(CLEAR)
    settings.m_CopperEdgeClearance = MM(0.3)
    settings.m_MinResolvedSpokes = 1    # every ground pad also has its own track
    default = settings.m_NetSettings.m_DefaultNetClass
    default.SetClearance(MM(CLEAR)); default.SetTrackWidth(MM(NARROW))
    default.SetViaDiameter(MM(VIA)); default.SetViaDrill(MM(DRILL))

    def point(x, y):
        return pcbnew.VECTOR2I(MM(OX + m * x), MM(OY - y))

    outline = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
    outline.SetPolyPoints([point(x, y) for x, y in design.OUTLINE[side]])
    outline.SetLayer(pcbnew.Edge_Cuts); outline.SetWidth(MM(0.1)); outline.SetFilled(False)
    board.Add(outline)

    nets = {}
    for name in sorted({n for p in design.BOARDS[side] for n in p.nets.values() if n}):
        nets[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(nets[name])
    for part in design.BOARDS[side]:
        lib, name = part.footprint.split(":")
        base = f"{HERE}/Controller.pretty" if lib == "Controller" else f"{FOOTPRINTS}/{lib}.pretty"
        fp = pcbnew.FootprintLoad(base, name)
        fp.SetReference(part.ref); fp.SetValue(part.value)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        board.Add(fp)
        x, y, rotation, face = part.at
        fp.SetPosition(point(x, y))
        if face == "B":
            fp.Flip(fp.GetPosition(), True)
        fp.SetOrientationDegrees(rotation if m > 0 else -rotation)
        given = {str(k): v for k, v in part.nets.items()}
        for pad in fp.Pads():
            net = given.get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
        for text in (fp.Reference(), fp.Value()):
            text.SetVisible(False)
    return board, nets


class Grid:
    """Bitmaps of where a track or a via centre may go."""

    def __init__(self, board, side):
        m = -1 if side == "left" else 1
        poly = [(OX + m * x, OY - y) for x, y in design.OUTLINE[side]]
        xs, ys = zip(*poly)
        self.x0, self.y0 = round(min(xs), 1), round(min(ys), 1)
        self.w, self.h = int((max(xs) - self.x0) / G) + 2, int((max(ys) - self.y0) / G) + 2
        gx, gy = np.meshgrid(self.x0 + G * np.arange(self.w), self.y0 + G * np.arange(self.h))
        self.points = np.column_stack([gx.ravel(), gy.ravel()])
        inside = Path(poly).contains_points(self.points).reshape(self.h, self.w)
        far = np.full((self.h, self.w), 1e9)
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            t = np.clip(((gx - ax) * (bx - ax) + (gy - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            far = np.minimum(far, np.hypot(gx - ax - t * (bx - ax), gy - ay - t * (by - ay)))
        self.edge = np.where(inside, far, -1)
        self.pads = [(p.GetNetname(), p) for p in board.GetPads()]
        self.pours = [(net, [(OX + m * x, OY - y) for x, y in corners]) for net, corners in design.POURS.get(side, [])]

    def pad_mask(self, pad, layer, grow):
        shape = pcbnew.SHAPE_POLY_SET()
        pad.TransformShapeToPolygon(shape, layer, MM(max(grow, 0)), MM(0.005))
        out = np.zeros((self.h, self.w), bool)
        for i in range(shape.OutlineCount()):
            line = shape.Outline(i)
            pts = [(pcbnew.ToMM(line.CPoint(k).x), pcbnew.ToMM(line.CPoint(k).y)) for k in range(line.PointCount())]
            out |= Path(pts).contains_points(self.points).reshape(self.h, self.w)
        return out

    def near(self, corners, reach):
        """Cells inside a polygon or closer to it than the given distance."""
        shape = pcbnew.SHAPE_POLY_SET(); shape.NewOutline()
        for x, y in corners:
            shape.Append(MM(x), MM(y))
        shape.Inflate(MM(reach), 8)
        line = shape.Outline(0)
        pts = [(pcbnew.ToMM(line.CPoint(k).x), pcbnew.ToMM(line.CPoint(k).y)) for k in range(line.PointCount())]
        return Path(pts).contains_points(self.points).reshape(self.h, self.w)

    def block(self, net, half):
        """Cells closed to this net's track centre, per layer, and to its via centre."""
        closed = np.stack([self.edge < EDGE + half] * 2)
        via = self.edge < EDGE + VIA / 2
        for name, pad in self.pads:
            for k, layer in enumerate(LAYERS):
                if not pad.IsOnLayer(layer):
                    continue
                if name != net:
                    closed[k] |= self.masks[id(pad)][k][half]
                    via |= self.masks[id(pad)][k]["via"]
                else:
                    via |= self.masks[id(pad)][k]["own"]
        for name, corners in self.pours:
            if name != net:
                closed[0] |= self.near(corners, CLEAR + half)
                via |= self.near(corners, CLEAR + VIA / 2)
        return closed, via

    def prepare(self):
        self.masks = {}
        for _, pad in self.pads:
            # A bare hole needs 0.25 mm to copper, more than a pad does.
            bare = 0.1 if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else 0
            self.masks[id(pad)] = {k: {NARROW / 2: self.pad_mask(pad, l, bare + CLEAR + NARROW / 2 + 0.015),
                                       WIDE / 2: self.pad_mask(pad, l, bare + CLEAR + WIDE / 2 + 0.015),
                                       "via": self.pad_mask(pad, l, bare + CLEAR + VIA / 2 + 0.015),
                                       "own": self.pad_mask(pad, l, VIA / 2),
                                       "core": self.pad_mask(pad, l, 0)}
                                   for k, l in enumerate(LAYERS) if pad.IsOnLayer(l)}


@numba.njit(cache=True)
def search(closed, via_closed, cost, via_cost, start, goal):
    """Cheapest path from any start cell to any goal cell. Cells are (layer, y, x)."""
    L, H, W = closed.shape
    # A lower limit on what is left, the distance to the box round all goals, steers the search towards them.
    _, gy, gx = np.nonzero(goal)
    y0, y1, x0, x1 = gy.min(), gy.max(), gx.min(), gx.max()

    def left(y, x):
        a, b = max(y0 - y, y - y1, 0), max(x0 - x, x - x1, 0)
        return max(a, b) + (math.sqrt(2) - 1) * min(a, b)
    dist = np.full((L, H, W), np.inf)
    prev = np.full((L, H, W), -1, np.int64)
    heap = [(0.0, 0)]
    heap.pop()
    for l in range(L):
        for y in range(H):
            for x in range(W):
                if start[l, y, x]:
                    dist[l, y, x] = 0.0
                    heapq.heappush(heap, (left(y, x), (l * H + y) * W + x))
    while heap:
        d, c = heapq.heappop(heap)
        l, y, x = c // W // H, c // W % H, c % W
        if d > dist[l, y, x] + left(y, x) + 1e-9:
            continue
        d = dist[l, y, x]
        if goal[l, y, x]:
            path = [c]
            while prev[l, y, x] >= 0:
                c = prev[l, y, x]
                l, y, x = c // W // H, c // W % H, c % W
                path.append(c)
            return path
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                if dy == 0 and dx == 0:
                    continue
                ny, nx = y + dy, x + dx
                if 0 <= ny < H and 0 <= nx < W and not closed[l, ny, nx]:
                    n = d + math.sqrt(dy * dy + dx * dx) * (1.0 + cost[l, ny, nx])
                    if n < dist[l, ny, nx]:
                        dist[l, ny, nx] = n
                        prev[l, ny, nx] = c
                        heapq.heappush(heap, (n + left(ny, nx), (l * H + ny) * W + nx))
        if not via_closed[y, x] and not closed[1 - l, y, x]:
            n = d + 12.0 + 8.0 * via_cost[y, x]
            if n < dist[1 - l, y, x]:
                dist[1 - l, y, x] = n
                prev[1 - l, y, x] = c
                heapq.heappush(heap, (n + left(y, x), ((1 - l) * H + y) * W + x))
    return [-1]


@numba.njit(cache=True)
def stamp(count, cells, radius, sign):
    """Adds or removes the discs a net claims, once per cell."""
    L, H, W = count.shape
    seen = np.zeros((L, H, W), np.bool_)
    r = int(radius) + 1
    for i in range(len(cells)):
        l, y, x = cells[i]
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                ny, nx = y + dy, x + dx
                if dy * dy + dx * dx <= radius * radius and 0 <= ny < H and 0 <= nx < W and not seen[l, ny, nx]:
                    seen[l, ny, nx] = True
                    count[l, ny, nx] += sign


class Router:
    def __init__(self, board, side):
        self.grid = Grid(board, side)
        self.grid.prepare()
        g = self.grid
        shape = (2, g.h, g.w)
        # How many nets claim each cell, as seen by a narrow track, a wide track and a via.
        self.claims = {k: np.zeros(shape, np.int32) for k in ("narrow", "wide", "via")}
        self.reach = {"narrow": NARROW / 2, "wide": WIDE / 2, "via": VIA / 2}
        self.history = np.zeros(shape)
        self.routes, self.half, self.blocks = {}, {}, {}
        groups = {}
        for name, pad in g.pads:
            if name:
                groups.setdefault(name, []).append(pad)
        self.pads = {n: p for n, p in groups.items() if len(p) > 1}
        for n in self.pads:
            self.half[n] = (WIDE if n in WIDE_NETS else NARROW) / 2
            self.blocks[n] = g.block(n, self.half[n])

    def claim(self, net, sign):
        segments, vias = self.routes.get(net, ([], []))
        for kind, reach in self.reach.items():
            for cells, own in ((segments, self.half[net]), ([(l, y, x) for y, x in vias for l in (0, 1)], VIA / 2)):
                if cells:
                    stamp(self.claims[kind], np.array(cells, np.int64), (own + CLEAR + reach) / G + 0.05, sign)

    def route(self, net, pressure):
        g, half = self.grid, self.half[net]
        kind = "wide" if net in WIDE_NETS else "narrow"
        closed, via_closed = self.blocks[net]
        cost = pressure * self.claims[kind] + self.history
        via_cost = (pressure * self.claims["via"] + self.history).sum(axis=0)
        pads = list(self.pads[net])

        def cells(pad):
            out = np.zeros(closed.shape, bool)
            for k in g.masks[id(pad)]:
                out[k] = g.masks[id(pad)][k]["core"]
            return out
        masks = [cells(p) for p in pads]
        open_ = closed.copy()
        tree = masks.pop(0)
        segments, vias, self.paths[net] = [], [], []
        while masks:
            goal = np.logical_or.reduce(masks)
            path = search(open_, via_closed, cost, via_cost, tree, goal)
            if path[0] < 0:
                raise RuntimeError(f"no way to route {net}")
            pts = [(c // g.w // g.h, c // g.w % g.h, c % g.w) for c in path]
            for a, b in zip(pts, pts[1:]):
                if a[0] != b[0]:
                    vias.append(a[1:])
            segments += pts
            self.paths[net].append(pts)
            for p in pts:
                tree[p] = True
            l, y, x = pts[0]
            hit = [i for i, mask in enumerate(masks) if mask[l, y, x]]
            for i in reversed(hit):
                tree |= masks.pop(i)
        self.routes[net] = (segments, vias)

    def conflicts(self, net):
        segments, vias = self.routes[net]
        kind = "wide" if net in WIDE_NETS else "narrow"
        bad = [c for c in segments if self.claims[kind][c] > 0]
        return bad + [(l, y, x) for y, x in vias for l in (0, 1) if self.claims["via"][l, y, x] > 0]

    def run(self, rounds=80):
        self.paths = {}
        order = sorted(self.pads, key=lambda n: (n == "GND", n not in WIDE_NETS, len(self.pads[n]), n))
        todo = order
        for i in range(rounds):
            for net in todo:
                self.claim(net, -1)
                self.route(net, 0.5 * 1.35 ** min(i, 18))
                self.claim(net, 1)
            todo, spots = [], 0
            for net in order:
                self.claim(net, -1)
                bad = self.conflicts(net)
                self.claim(net, 1)
                if bad:
                    todo.append(net); spots += len(bad)
                    for c in bad:
                        self.history[c] += HISTORY * (1 if i < 20 else 1.12 ** min(i - 20, 40))
            print(f"  round {i + 1}: {len(todo)} nets clash at {spots} cells", *todo[:4], flush=True)
            if not todo:
                return True
            if i % 8 == 7:      # nets in the way of the last few clashes get a chance to move too
                todo = order
        return False

    def draw(self, board, nets):
        g = self.grid

        def at(y, x):
            return pcbnew.VECTOR2I(MM(round(g.x0 + G * x, 3)), MM(round(g.y0 + G * y, 3)))
        for net, paths in self.paths.items():
            done = set()
            for pts in paths:
                i = 0
                while i < len(pts) - 1:
                    a, b = pts[i], pts[i + 1]
                    if a[0] != b[0]:
                        if a[1:] not in done:
                            done.add(a[1:])
                            v = pcbnew.PCB_VIA(board)
                            v.SetPosition(at(*a[1:])); v.SetWidth(MM(VIA)); v.SetDrill(MM(DRILL)); v.SetNet(nets[net])
                            board.Add(v)
                        i += 1
                        continue
                    step, j = (b[1] - a[1], b[2] - a[2]), i + 1
                    while j + 1 < len(pts) and pts[j + 1][0] == a[0] and (pts[j + 1][1] - pts[j][1], pts[j + 1][2] - pts[j][2]) == step:
                        j += 1
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(at(*a[1:])); t.SetEnd(at(*pts[j][1:]))
                    t.SetWidth(MM(2 * self.half[net])); t.SetLayer(LAYERS[a[0]]); t.SetNet(nets[net])
                    board.Add(t)
                    i = j


def pour(board, nets, side):
    m = -1 if side == "left" else 1
    for layer in LAYERS:
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer); zone.SetNet(nets["GND"])
        zone.SetLocalClearance(MM(0.2)); zone.SetMinThickness(MM(0.2))
        zone.SetThermalReliefGap(MM(0.2)); zone.SetThermalReliefSpokeWidth(MM(0.25))
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        line = zone.Outline(); line.NewOutline()
        for x, y in design.OUTLINE[side]:
            line.Append(MM(OX + m * x), MM(OY - y))
        board.Add(zone)
    # Copper areas on the front that carry the charging current. The router keeps other nets out of them.
    for i, (net, corners) in enumerate(design.POURS.get(side, [])):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(pcbnew.F_Cu); zone.SetNet(nets[net]); zone.SetAssignedPriority(i + 1)
        zone.SetLocalClearance(MM(0.15)); zone.SetMinThickness(MM(0.25))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        line = zone.Outline(); line.NewOutline()
        for x, y in corners:
            line.Append(MM(OX + m * x), MM(OY - y))
        board.Add(zone)


def main(side):
    print(side, "board")
    board, nets = place(side)
    path = f"{HERE}/{side}-board.kicad_pcb"
    router = Router(board, side)
    clean = router.run()
    router.draw(board, nets)
    pour(board, nets, side)
    pcbnew.SaveBoard(path, board)
    board = pcbnew.LoadBoard(path)      # the zone filler needs a board that was read from a file
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(path, board)
    report = f"{HERE}/{side}-board-drc.txt"
    pcbnew.WriteDRCReport(board, report, pcbnew.EDA_UNITS_MILLIMETRES, True)
    print("  no clashes" if clean else "  CLASHES LEFT", "|", f"see {os.path.basename(report)}")


if __name__ == "__main__":
    for side in sys.argv[1:] or design.BOARDS:
        main(side)
