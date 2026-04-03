"""
app.py — Fitting Machine: Office Layout Generator
Streamlit application. Run with: streamlit run app.py
"""

import streamlit as st
import json
import random
import copy

from domain import SPACE_TYPES, DEFAULT_ADJACENCY, compute_occupancy, get_adjacency_matrix
from generator import generate_layouts
from scorer import score_layout
from render import render_floor_plan, render_radar

st.set_page_config(page_title="Fitting Machine", layout="wide", initial_sidebar_state="expanded")

# ─── Custom CSS ──────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0f1117; }
    section[data-testid="stSidebar"] { background-color: #1a1d27; }
    .block-container { padding-top: 1rem; }
    h1, h2, h3 { color: #e4e5ea !important; }
    .metric-card { background: #1a1d27; border: 1px solid #2a2d3a; border-radius: 8px; padding: 12px 16px; margin-bottom: 8px; }
    .score-big { font-size: 42px; font-weight: 700; font-family: 'JetBrains Mono', monospace; }
    .blind-warning { background: #7f1d1d; border: 1px solid #ef4444; border-radius: 6px; padding: 8px 12px; color: #fca5a5; margin-bottom: 8px; }
    .good { color: #22c55e; }
    .mid { color: #eab308; }
    .bad { color: #ef4444; }
</style>
""", unsafe_allow_html=True)

# ─── State Init ──────────────────────────────────────────────
if "adj_matrix" not in st.session_state:
    st.session_state.adj_matrix = get_adjacency_matrix()
if "layouts" not in st.session_state:
    st.session_state.layouts = []
if "scored" not in st.session_state:
    st.session_state.scored = []

ALL_CODES = list(SPACE_TYPES.keys())

def score_class(v):
    if v >= 80: return "good"
    if v >= 60: return "mid"
    return "bad"

# ─── Sidebar: Inputs ─────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⬡ FITTING MACHINE")
    st.caption("Office Layout Generator")

    st.markdown("### Floor Dimensions")
    c1, c2 = st.columns(2)
    floor_w = c1.number_input("Width (m)", 5, 200, 30, 1)
    floor_h = c2.number_input("Height (m)", 5, 200, 20, 1)
    st.caption(f"Total floor area: **{floor_w * floor_h:.0f} m²**")

    st.markdown("### Space Programme")
    st.caption("Set count for each space type. 0 = excluded.")

    # Editable programme
    if "programme" not in st.session_state:
        st.session_state.programme = [
            {"code": "REC", "count": 1}, {"code": "IO", "count": 4},
            {"code": "OCW", "count": 1}, {"code": "MRS", "count": 2},
            {"code": "K", "count": 1}, {"code": "WC", "count": 1},
        ]

    prog = st.session_state.programme
    new_prog = []
    for entry in prog:
        st_info = SPACE_TYPES[entry["code"]]
        cols = st.columns([1, 3, 1.5, 1.5])
        cols[0].markdown(f"**{entry['code']}**")
        cols[1].caption(f"{st_info.name}")
        cols[2].caption(f"{st_info.area_mean:.0f}m²")
        new_count = cols[3].number_input(
            f"count_{entry['code']}", 0, 50, entry["count"],
            key=f"prog_{entry['code']}", label_visibility="collapsed"
        )
        new_prog.append({"code": entry["code"], "count": new_count})
    st.session_state.programme = new_prog

    # Add space type
    available = [c for c in ALL_CODES if c not in [p["code"] for p in prog]]
    if available:
        add_code = st.selectbox("Add space type", [""] + available, index=0)
        if add_code:
            st.session_state.programme.append({"code": add_code, "count": 1})
            st.rerun()

    st.markdown("### Generation Controls")
    iterations = st.slider("Iterations", 10, 200, 50, 10)
    threshold = st.slider("Min score threshold", 0, 100, 30, 5)
    corridor_mode = st.selectbox("Corridor mode", ["horizontal", "vertical", "L-shape", "none"], index=0)

    # Occupancy preview
    occ = compute_occupancy(st.session_state.programme, floor_w * floor_h)
    st.markdown("### 👥 Occupancy Estimate")
    st.metric("Total occupants", f"{occ['total_people']} people")
    if occ["total_people"] > 0:
        st.metric("Density", f"{occ['sqm_per_person']:.1f} m²/person")
    for bd in occ["breakdown"]:
        st.caption(f"  {bd['code']} × {bd['count']}: ~{bd['people']} people ({bd['sqm_pp']}m²/person)")

    st.markdown("---")

    # Adjacency matrix
    with st.expander("Adjacency Matrix (click to edit)"):
        st.caption("Values: -1 (avoid) to +3 (must be adjacent)")
        active_codes = [p["code"] for p in st.session_state.programme if p["count"] > 0]
        if len(active_codes) > 1:
            edited = {}
            for r in active_codes:
                edited[r] = {}
                for c in active_codes:
                    if r == c:
                        continue
                    key = f"adj_{r}_{c}"
                    current = st.session_state.adj_matrix.get(r, {}).get(c, 0)
                    edited[r][c] = current
            
            # Display as dataframe-style
            import pandas as pd
            df_data = {}
            for r in active_codes:
                row = {}
                for c in active_codes:
                    if r == c:
                        row[c] = "—"
                    else:
                        row[c] = st.session_state.adj_matrix.get(r, {}).get(c, 0)
                df_data[r] = row
            df = pd.DataFrame(df_data).T
            st.dataframe(df, use_container_width=True)
            st.caption("To edit: modify values in domain.py or use the defaults.")

        if st.button("Reset Matrix"):
            st.session_state.adj_matrix = get_adjacency_matrix()

    # GENERATE
    st.markdown("---")
    generate = st.button("🚀 Generate Layouts", type="primary", use_container_width=True)


# ─── Generation ──────────────────────────────────────────────
if generate:
    with st.spinner(f"Generating {iterations} diverse layouts..."):
        active_prog = [p for p in st.session_state.programme if p["count"] > 0]
        raw_layouts = generate_layouts(
            active_prog, floor_w, floor_h, iterations,
            st.session_state.adj_matrix, corridor_mode, SPACE_TYPES
        )
        # Score all
        scored = []
        for layout in raw_layouts:
            result = score_layout(
                layout["rooms"], floor_w, floor_h, st.session_state.adj_matrix
            )
            result["id"] = layout["id"]
            result["strategy"] = layout["strategy"]
            scored.append(result)

        # Filter by threshold (progressive lowering)
        t = threshold
        filtered = [s for s in scored if s["total_score"] >= t]
        while len(filtered) < 3 and t > 0:
            t -= 5
            filtered = [s for s in scored if s["total_score"] >= t]

        filtered.sort(key=lambda x: -x["total_score"])
        st.session_state.scored = filtered[:iterations]

    st.success(f"Generated {len(st.session_state.scored)} layouts above threshold ({t})")


# ─── Main Area ───────────────────────────────────────────────
scored = st.session_state.scored

if not scored:
    st.markdown("## ⬡ Fitting Machine")
    st.markdown("Configure your space programme in the sidebar and click **Generate Layouts**.")
    st.markdown("---")
    st.markdown("""
    **What this does:**
    - Generates multiple office floor plan layouts using squarified treemap + slicing tree algorithms
    - Scores each layout against empirical target values from architectural case studies
    - Ranks layouts and flags issues (blind rooms, poor adjacency, etc.)
    - Provides occupancy metrics and density calculations
    """)
    st.stop()

# Layout gallery
st.markdown(f"### 📐 {len(scored)} Layouts Ranked")

# Thumbnail selection
cols_per_row = 10
selected_idx = st.session_state.get("selected_layout", 0)

# Show top layouts as selectable gallery
gallery_cols = st.columns(min(cols_per_row, len(scored)))
display_count = min(cols_per_row * 5, len(scored))

col_idx = 0
for i in range(display_count):
    if col_idx >= cols_per_row:
        gallery_cols = st.columns(cols_per_row)
        col_idx = 0
    layout = scored[i]
    sc = layout["total_score"]
    n_blind = layout["n_blind"]
    label = f"#{i+1} — {sc:.0f}"
    if n_blind > 0:
        label += f" ⚠{n_blind}"
    with gallery_cols[col_idx]:
        if st.button(label, key=f"sel_{i}", use_container_width=True):
            st.session_state.selected_layout = i
    col_idx += 1

selected_idx = st.session_state.get("selected_layout", 0)
if selected_idx >= len(scored):
    selected_idx = 0

current = scored[selected_idx]

# ─── Layout Detail ───────────────────────────────────────────
st.markdown("---")

col_plan, col_info = st.columns([3, 1.5])

with col_plan:
    tab1, tab2, tab3 = st.tabs(["🗺 Floor Plan", "📊 Score Breakdown", "🏠 Room Details"])

    with tab1:
        fig = render_floor_plan(
            current["rooms"], floor_w, floor_h,
            scores=current["scores"],
            title=f"Layout #{selected_idx + 1} — Score: {current['total_score']:.1f} — Strategy: {current['strategy']}"
        )
        st.pyplot(fig, use_container_width=True)

        # Blind room warnings
        blind_rooms = [r for r in current["rooms"] if r.is_blind and not r.is_hallway]
        if blind_rooms:
            st.markdown(f'<div class="blind-warning">⚠ <strong>{len(blind_rooms)} blind room(s)</strong> detected — '
                        f'not connected to corridor or open workspace: '
                        f'{", ".join(r.code for r in blind_rooms)}</div>', unsafe_allow_html=True)

    with tab2:
        labels = {"area": "Area (20%)", "adj": "Adjacency (30%)", "W": "Width (15%)",
                  "L": "Length (10%)", "facade": "Facade (10%)", "prop": "Proportion (8%)", "ata": "A/TA (7%)"}
        for k, lbl in labels.items():
            v = current["components"][k]
            sc_cls = score_class(v)
            st.markdown(f'**{lbl}**: <span class="{sc_cls}">{v:.1f}</span> / 100', unsafe_allow_html=True)
            st.progress(v / 100)

    with tab3:
        for i, room in enumerate(current["rooms"]):
            if room.is_hallway:
                continue
            sc = current["scores"][i]
            st_info = SPACE_TYPES.get(room.code)
            sc_cls = score_class(sc["total"])
            blind_tag = " ⚠ BLIND" if room.is_blind else ""

            with st.expander(f"{room.code} — {st_info.name if st_info else '?'} — "
                             f"Score: {sc['total']:.1f}{blind_tag}"):
                c1, c2 = st.columns(2)
                c1.metric("Short side (W)", f"{room.short_side:.2f}m", f"target {st_info.W_mean}m")
                c2.metric("Long side (L)", f"{room.long_side:.2f}m", f"target {st_info.L_mean}m")
                c1.metric("Area", f"{room.area:.1f}m²", f"target {st_info.area_mean:.1f}m²")
                c2.metric("Facade", "✓ Yes" if room.on_facade else "✗ No",
                          f"expected {st_info.facade_pct*100:.0f}%")
                nbrs = [n["code"] for n in room.neighbors if n["code"] != "HALL"]
                st.caption(f"Neighbors: {', '.join(nbrs) if nbrs else 'none'}")
                if room.is_blind:
                    st.error("⚠ This room is BLIND — not connected to corridor or open workspace.")
                # Component scores
                for k in ["area", "adj", "W", "L", "facade", "prop", "ata"]:
                    st.caption(f"  {k}: {sc[k]:.1f}")


with col_info:
    # Score summary
    ts = current["total_score"]
    sc_cls = score_class(ts)
    st.markdown(f'<div class="metric-card"><div class="score-big {sc_cls}">{ts:.1f}</div>'
                f'<div style="color:#555">/ 100</div></div>', unsafe_allow_html=True)

    st.caption(f"Strategy: {current['strategy']}")
    st.caption(f"Rooms: {sum(1 for r in current['rooms'] if not r.is_hallway)}")
    st.caption(f"Blind rooms: {current['n_blind']}")

    # Radar
    fig_radar = render_radar(current["components"])
    st.pyplot(fig_radar, use_container_width=True)

    # Occupancy for this layout
    occ = compute_occupancy(st.session_state.programme, floor_w * floor_h)
    st.markdown("#### 👥 Occupancy")
    st.metric("People", f"{occ['total_people']}")
    if occ['total_people'] > 0:
        st.metric("m² / person", f"{occ['sqm_per_person']:.1f}")

    # Export
    st.markdown("#### 📥 Export")
    export_data = {
        "floor": {"width": floor_w, "height": floor_h, "area": floor_w * floor_h},
        "total_score": current["total_score"],
        "components": current["components"],
        "strategy": current["strategy"],
        "occupancy": occ,
        "n_blind_rooms": current["n_blind"],
        "rooms": [
            {
                "code": r.code, "name": SPACE_TYPES.get(r.code, {}).name if SPACE_TYPES.get(r.code) else r.code,
                "x": round(r.x, 3), "y": round(r.y, 3),
                "w": round(r.w, 3), "h": round(r.h, 3),
                "area": round(r.area, 2),
                "on_facade": r.on_facade, "is_blind": r.is_blind,
                "neighbors": [n["code"] for n in r.neighbors if n["code"] != "HALL"],
            }
            for r in current["rooms"] if not r.is_hallway
        ],
        "corridors": [
            {"x": round(r.x, 3), "y": round(r.y, 3), "w": round(r.w, 3), "h": round(r.h, 3)}
            for r in current["rooms"] if r.is_hallway
        ],
    }
    st.download_button("Download JSON", json.dumps(export_data, indent=2),
                       file_name=f"layout-{selected_idx + 1}.json", mime="application/json")
