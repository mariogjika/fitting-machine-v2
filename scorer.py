"""
scorer.py — Layout scoring engine.
7 components: Area, Adjacency, W, L, Facade, Proportion, A/TA.
Weights: 20%, 30%, 15%, 10%, 10%, 8%, 7%.
Includes blind-room penalty.
"""

from typing import List, Dict
from generator import Room
from domain import SPACE_TYPES

def clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, v))


def score_room(room: Room, total_area: float, adj_matrix: dict) -> dict:
    if room.is_hallway:
        return {k: 100.0 for k in ["area","adj","W","L","facade","prop","ata","total"]}

    st = SPACE_TYPES.get(room.code)
    if not st:
        return {k: 50.0 for k in ["area","adj","W","L","facade","prop","ata","total"]}

    Wa = room.short_side
    La = room.long_side
    Aa = room.area
    pa = Wa / max(La, 1e-9)

    # C1 Area
    if st.area_SD > 0:
        S_area = clamp(100 - (abs(Aa - st.area_mean) / st.area_SD) * st.CW_area * 100)
    else:
        S_area = 100.0 if abs(Aa - st.area_mean) < 0.5 else 50.0

    # C2 Adjacency
    nc = [n["code"] for n in room.neighbors if n["code"] != "HALL"]
    reward, max_r = 0.0, 0.0
    for adj in [st.adj1, st.adj2, st.adj3]:
        if adj is None:
            continue
        max_r += adj.pct * 100
        if adj.code in nc:
            reward += adj.pct * 100
    pen = 25 if st.least in nc else 0
    S_adj_brief = clamp((reward / max_r) * 100 - pen) if max_r > 0 else 75.0

    # User matrix component
    ub, uc = 0.0, 0
    if room.code in adj_matrix:
        for c in nc:
            p = adj_matrix[room.code].get(c)
            if p is not None:
                ub += p
                uc += 1
    uf = clamp(50 + (ub / uc) * 15) if uc > 0 else 75.0
    S_adj = S_adj_brief * 0.6 + uf * 0.4

    # C3 W
    if st.W_SD > 0:
        S_W = clamp(100 - ((Wa - st.W_mean) ** 2 / st.W_SD ** 2) * st.CW_W * 100)
    else:
        S_W = 100.0 if abs(Wa - st.W_mean) < 0.5 else 50.0

    # C4 L
    if st.L_SD > 0:
        S_L = clamp(100 - ((La - st.L_mean) ** 2 / st.L_SD ** 2) * st.CW_L * 100)
    else:
        S_L = 100.0 if abs(La - st.L_mean) < 0.5 else 50.0

    # C5 Facade
    if st.facade_pct >= 0.90:
        S_facade = 100.0 if room.on_facade else 0.0
    elif st.facade_pct <= 0.10:
        S_facade = 70.0 if room.on_facade else 100.0
    else:
        S_facade = clamp(100 - abs(st.facade_pct - (1.0 if room.on_facade else 0.0)) * 100)

    # C6 Proportion
    S_prop = clamp(100 - (abs(pa - st.prop_mean) * 20) * st.CW_prop * 100)

    # C7 A/TA
    if st.ata_SD > 0:
        S_ata = clamp(100 - (abs((Aa / total_area) - st.ata_mean) / st.ata_SD) * st.CW_ata * 100)
    else:
        S_ata = 100.0 if abs((Aa / total_area) - st.ata_mean) < 0.005 else 50.0

    total = (S_area * 0.20 + S_adj * 0.30 + S_W * 0.15 +
             S_L * 0.10 + S_facade * 0.10 + S_prop * 0.08 + S_ata * 0.07)

    # Blind room penalty: -20 points
    if room.is_blind:
        total = max(0, total - 20)

    return {"area": S_area, "adj": S_adj, "W": S_W, "L": S_L,
            "facade": S_facade, "prop": S_prop, "ata": S_ata, "total": total}


def score_layout(rooms: List[Room], floor_w: float, floor_h: float, adj_matrix: dict) -> dict:
    total_area = floor_w * floor_h
    scorable = [r for r in rooms if not r.is_hallway]
    scores = [score_room(r, total_area, adj_matrix) for r in rooms]
    scorable_scores = [s for r, s in zip(rooms, scores) if not r.is_hallway]

    N = len(scorable_scores) or 1
    components = {}
    for k in ["area", "adj", "W", "L", "facade", "prop", "ata"]:
        components[k] = sum(s[k] for s in scorable_scores) / N

    layout_score = (components["area"] * 0.20 + components["adj"] * 0.30 +
                    components["W"] * 0.15 + components["L"] * 0.10 +
                    components["facade"] * 0.10 + components["prop"] * 0.08 +
                    components["ata"] * 0.07)

    n_blind = sum(1 for r in rooms if r.is_blind and not r.is_hallway)

    return {
        "rooms": rooms,
        "scores": scores,
        "components": components,
        "total_score": layout_score,
        "n_blind": n_blind,
    }
