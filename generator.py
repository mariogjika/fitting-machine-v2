"""
generator.py — Layout generation using multiple strategies for diversity.
Squarified treemap, slicing tree, strip layout, with corridor insertion.
"""

import random
import math
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field

@dataclass
class Room:
    code: str
    x: float
    y: float
    w: float
    h: float
    weight: float = 0.0
    is_hallway: bool = False
    neighbors: List[dict] = field(default_factory=list)
    on_facade: bool = False
    is_blind: bool = False  # connectivity flag

    @property
    def area(self):
        return self.w * self.h

    @property
    def short_side(self):
        return min(self.w, self.h)

    @property
    def long_side(self):
        return max(self.w, self.h)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

CORRIDOR_WIDTH = 1.5  # metres


# ─── Squarified Treemap ───────────────────────────────────────
def _squarify(items, rect):
    """Squarified treemap: places rooms as near-square as possible."""
    if not items:
        return []
    if len(items) == 1:
        it = items[0]
        return [Room(code=it["code"], x=rect[0], y=rect[1], w=rect[2], h=rect[3], weight=it["weight"])]

    rx, ry, rw, rh = rect
    total_w = sum(i["weight"] for i in items)
    is_wide = rw >= rh
    side = rh if is_wide else rw

    row, row_w, best_ratio, split_idx = [], 0.0, float("inf"), 0
    for i, item in enumerate(items):
        row.append(item)
        row_w += item["weight"]
        rw_frac = row_w / total_w
        row_size = rw * rw_frac if is_wide else rh * rw_frac
        rw_sum = sum(it["weight"] for it in row)
        worst = 0
        for it in row:
            item_size = side * (it["weight"] / rw_sum)
            ratio = max(row_size / max(item_size, 1e-9), item_size / max(row_size, 1e-9))
            worst = max(worst, ratio)
        if worst <= best_ratio:
            best_ratio = worst
            split_idx = i + 1
        else:
            break

    row_items = items[:split_idx]
    rest = items[split_idx:]
    row_total = sum(i["weight"] for i in row_items)
    frac = row_total / total_w
    results = []

    if is_wide:
        row_w2 = rw * frac
        cy = ry
        for it in row_items:
            h2 = rh * (it["weight"] / row_total)
            results.append(Room(code=it["code"], x=rx, y=cy, w=row_w2, h=h2, weight=it["weight"]))
            cy += h2
        if rest:
            results.extend(_squarify(rest, (rx + row_w2, ry, rw - row_w2, rh)))
    else:
        row_h2 = rh * frac
        cx = rx
        for it in row_items:
            w2 = rw * (it["weight"] / row_total)
            results.append(Room(code=it["code"], x=cx, y=ry, w=w2, h=row_h2, weight=it["weight"]))
            cx += w2
        if rest:
            results.extend(_squarify(rest, (rx, ry + row_h2, rw, rh - row_h2)))
    return results


# ─── Slicing Tree ─────────────────────────────────────────────
def _slicing_tree(items, rect, depth=0):
    if not items:
        return []
    rx, ry, rw, rh = rect
    if len(items) == 1:
        return [Room(code=items[0]["code"], x=rx, y=ry, w=rw, h=rh, weight=items[0]["weight"])]

    split_v = (depth % 2 == 0) == (rw >= rh)
    n = len(items)
    mid = max(1, min(n - 1, n // 2 + random.randint(-max(1, n // 4), max(1, n // 4))))
    left, right = items[:mid], items[mid:]
    lw = sum(i["weight"] for i in left)
    tw = sum(i["weight"] for i in items)
    ratio = lw / tw

    if split_v:
        return (_slicing_tree(left, (rx, ry, rw * ratio, rh), depth + 1) +
                _slicing_tree(right, (rx + rw * ratio, ry, rw * (1 - ratio), rh), depth + 1))
    else:
        return (_slicing_tree(left, (rx, ry, rw, rh * ratio), depth + 1) +
                _slicing_tree(right, (rx, ry + rh * ratio, rw, rh * (1 - ratio)), depth + 1))


# ─── Strip Layout ─────────────────────────────────────────────
def _strip_layout(items, rect, horizontal=True):
    if not items:
        return []
    rx, ry, rw, rh = rect
    total_w = sum(i["weight"] for i in items)
    num_strips = min(len(items), random.randint(2, 4))
    strips = []
    idx = 0
    for s in range(num_strips):
        count = max(1, round(len(items) / num_strips)) if s < num_strips - 1 else len(items) - idx
        if count > 0:
            strips.append(items[idx:idx + count])
        idx += count

    results = []
    pos = ry if horizontal else rx
    for strip in strips:
        sw = sum(i["weight"] for i in strip)
        strip_size = (rh if horizontal else rw) * (sw / total_w)
        inner_pos = rx if horizontal else ry
        for item in strip:
            item_size = (rw if horizontal else rh) * (item["weight"] / sw)
            if horizontal:
                results.append(Room(code=item["code"], x=inner_pos, y=pos, w=item_size, h=strip_size, weight=item["weight"]))
                inner_pos += item_size
            else:
                results.append(Room(code=item["code"], x=pos, y=inner_pos, w=strip_size, h=item_size, weight=item["weight"]))
                inner_pos += item_size
        pos += strip_size
    return results


# ─── Corridor Insertion ───────────────────────────────────────
def _distribute_rooms(items, n_buckets, bucket_areas):
    """Distribute rooms across buckets by weight-balancing."""
    sorted_items = sorted(items, key=lambda x: -x["weight"])
    buckets = [[] for _ in range(n_buckets)]
    bucket_weights = [0.0] * n_buckets
    for item in sorted_items:
        # Pick bucket with most remaining capacity
        best = 0
        best_ratio = float("inf")
        for z in range(n_buckets):
            ratio = bucket_weights[z] / max(bucket_areas[z], 1)
            if ratio < best_ratio:
                best_ratio = ratio
                best = z
        buckets[best].append(item)
        bucket_weights[best] += item["weight"]
    return buckets


def _insert_corridor(items, floor_w, floor_h, mode):
    halls = []
    cw = CORRIDOR_WIDTH

    if mode == "horizontal":
        cy = floor_h / 2 - cw / 2
        halls.append(Room(code="HALL", x=0, y=cy, w=floor_w, h=cw, is_hallway=True))
        top_rect = (0, 0, floor_w, cy)
        bot_rect = (0, cy + cw, floor_w, floor_h - cy - cw)
        shuffled = list(items)
        random.shuffle(shuffled)
        buckets = _distribute_rooms(shuffled, 2, [floor_w * cy, floor_w * (floor_h - cy - cw)])
        return halls + _squarify(buckets[0], top_rect) + _squarify(buckets[1], bot_rect)

    elif mode == "vertical":
        cx = floor_w / 2 - cw / 2
        halls.append(Room(code="HALL", x=cx, y=0, w=cw, h=floor_h, is_hallway=True))
        left_rect = (0, 0, cx, floor_h)
        right_rect = (cx + cw, 0, floor_w - cx - cw, floor_h)
        shuffled = list(items)
        random.shuffle(shuffled)
        buckets = _distribute_rooms(shuffled, 2, [cx * floor_h, (floor_w - cx - cw) * floor_h])
        return halls + _squarify(buckets[0], left_rect) + _squarify(buckets[1], right_rect)

    elif mode == "L-shape":
        cx = floor_w * 0.38
        cy = floor_h / 2 - cw / 2
        halls.append(Room(code="HALL", x=cx, y=0, w=cw, h=cy + cw, is_hallway=True))
        halls.append(Room(code="HALL", x=cx, y=cy, w=floor_w - cx, h=cw, is_hallway=True))
        zones = [
            (0, 0, cx, floor_h),
            (cx + cw, 0, floor_w - cx - cw, cy),
            (cx + cw, cy + cw, floor_w - cx - cw, floor_h - cy - cw),
        ]
        zone_areas = [z[2] * z[3] for z in zones]
        shuffled = list(items)
        random.shuffle(shuffled)
        buckets = _distribute_rooms(shuffled, 3, zone_areas)
        result = list(halls)
        for z_idx, zone in enumerate(zones):
            if buckets[z_idx]:
                result.extend(_squarify(buckets[z_idx], zone))
        return result

    # fallback: no corridor
    return _squarify(items, (0, 0, floor_w, floor_h))


# ─── Connectivity Check ──────────────────────────────────────
def compute_neighbors(rooms: List[Room], floor_w: float, floor_h: float):
    """Compute neighbors and facade status for all rooms. Flag blind rooms."""
    EPS = 0.05
    for i, r in enumerate(rooms):
        r.neighbors = []
        for j, o in enumerate(rooms):
            if i == j:
                continue
            x_ov = max(0, min(r.x + r.w, o.x + o.w) - max(r.x, o.x))
            y_ov = max(0, min(r.y + r.h, o.y + o.h) - max(r.y, o.y))
            touch_x = abs(r.x + r.w - o.x) < EPS or abs(o.x + o.w - r.x) < EPS
            touch_y = abs(r.y + r.h - o.y) < EPS or abs(o.y + o.h - r.y) < EPS
            shared = 0
            if touch_x and y_ov > EPS:
                shared = y_ov
            elif touch_y and x_ov > EPS:
                shared = x_ov
            if shared > 0.05:
                r.neighbors.append({"code": o.code, "idx": j, "shared_edge": shared})
        r.on_facade = (r.x < EPS or r.y < EPS or
                       abs(r.x + r.w - floor_w) < EPS or
                       abs(r.y + r.h - floor_h) < EPS)

    # Connectivity: BFS from corridors and OCW to find reachable rooms
    hall_and_ocw = {i for i, r in enumerate(rooms) if r.is_hallway or r.code == "OCW"}
    visited = set(hall_and_ocw)
    queue = list(hall_and_ocw)
    while queue:
        ci = queue.pop(0)
        for nb in rooms[ci].neighbors:
            ni = nb["idx"]
            if ni not in visited:
                visited.add(ni)
                queue.append(ni)

    for i, r in enumerate(rooms):
        if r.is_hallway:
            r.is_blind = False
        else:
            r.is_blind = i not in visited


# ─── Main Generator ──────────────────────────────────────────
STRATEGIES = ["squarify", "squarify", "slicing", "slicing", "strip-h", "strip-v"]


def generate_layouts(programme, floor_w, floor_h, iterations, adj_matrix, corridor_mode, space_types):
    """Generate diverse layout candidates."""
    from domain import SPACE_TYPES as ST

    room_list = []
    for entry in programme:
        code = entry["code"]
        count = entry["count"]
        st = ST.get(code)
        if not st or count <= 0:
            continue
        for _ in range(count):
            room_list.append({"code": code, "weight": st.area_mean})

    if not room_list:
        return []

    layouts = []
    seen_sigs = set()

    for it in range(iterations * 3):
        if len(layouts) >= iterations:
            break

        strat = STRATEGIES[it % len(STRATEGIES)]

        # Shuffle + jitter weights ±20%
        shuffled = list(room_list)
        random.shuffle(shuffled)
        shuffled = [{"code": r["code"], "weight": r["weight"] * (0.80 + random.random() * 0.40)} for r in shuffled]

        rect = (0, 0, floor_w, floor_h)

        if corridor_mode != "none":
            rooms = _insert_corridor(shuffled, floor_w, floor_h, corridor_mode)
        else:
            if strat == "slicing":
                rooms = _slicing_tree(shuffled, rect, random.randint(0, 1))
            elif strat == "strip-h":
                rooms = _strip_layout(shuffled, rect, horizontal=True)
            elif strat == "strip-v":
                rooms = _strip_layout(shuffled, rect, horizontal=False)
            else:
                rooms = _squarify(shuffled, rect)

        # Diversity: spatial signature
        sig = "|".join(sorted(f"{r.code}:{round(r.x / floor_w * 8)}{round(r.y / floor_h * 8)}" for r in rooms if not r.is_hallway))
        if sig in seen_sigs:
            continue
        seen_sigs.add(sig)

        # Compute neighbors + connectivity
        compute_neighbors(rooms, floor_w, floor_h)

        layouts.append({
            "id": len(layouts),
            "strategy": strat,
            "rooms": rooms,
        })

    return layouts
