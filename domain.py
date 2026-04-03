"""
domain.py — Canonical space types, brief database, default adjacency matrix.
All target values from Thesis_Brief_FINAL.docx (Room_Criteria_Tables).
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, List, Tuple
import copy

@dataclass
class AdjTarget:
    code: str
    pct: float  # decimal 0-1

@dataclass
class SpaceType:
    code: str
    name: str
    # Dimensional
    W_mean: float; W_SD: float; W_cons: float
    L_mean: float; L_SD: float; L_cons: float
    # Area
    area_mean: float; area_SD: float; area_cons: float
    # Proportion
    prop_mean: float; prop_cons: float
    # Area / Total Area
    ata_mean: float; ata_SD: float; ata_cons: float
    # Facade
    facade_pct: float
    # Adjacency targets
    adj1: Optional[AdjTarget]; adj2: Optional[AdjTarget]; adj3: Optional[AdjTarget]
    least: str
    # Consistency weights (precomputed from cons%)
    CW_W: float; CW_L: float; CW_area: float; CW_prop: float; CW_ata: float
    # Rendering
    color: str
    # Occupancy: m² per person (0 = not applicable)
    sqm_per_person: float = 0.0
    # Whether room requires exterior connection
    requires_exterior: bool = False

def _a(code, pct):
    return AdjTarget(code, pct) if code else None

SPACE_TYPES: Dict[str, SpaceType] = {
    "REC": SpaceType("REC","Reception",3.7,0.828,0.844,6.28,1.512,0.785,23.922,10.673,0.898,0.596,0.699,0.02,0.01,0.851,1.0,_a("TPO",0.40),_a("OCW",0.40),_a("IO",0.20),"BR",0.5,0.5,0.5,0.1,0.5,"#E8D5B7",0,True),
    "IO":  SpaceType("IO","Individual Office",2.612,0.215,0.968,3.918,0.678,0.912,10.189,1.727,0.984,0.689,0.529,0.01,0,0.957,0.647,_a("OCW",0.412),_a("MRM",0.294),_a("MRS",0.235),"BR",1.0,1.0,1.0,0.1,1.0,"#A8D8EA",10.0,True),
    "TPO": SpaceType("TPO","Two Person Office",3.15,0.327,0.945,4.8,0.593,0.925,15.277,3.52,0.967,0.658,1.0,0.01,0.01,0.933,0.833,_a("IO",0.333),_a("K",0.333),_a("OCW",0.333),"BR",1.0,1.0,1.0,1.0,1.0,"#98D1C8",7.5,True),
    "OCW": SpaceType("OCW","Open Workspace",10.9,4.99,0.0,20.09,6.673,0.0,188.722,104.17,0.0,0.562,0.32,0.11,0.07,0.0,0.90,_a("IO",0.70),_a("TPO",0.40),_a("K",0.40),"BR",0.1,0.1,0.1,0.1,0.1,"#FFE0B2",6.0,True),
    "QR":  SpaceType("QR","Quiet Room",1.955,0.444,0.922,2.536,0.687,0.911,5.132,2.284,0.979,0.799,0.423,0.0,0,0.964,1.0,_a("PR",0.455),_a("ST",0.364),_a("OCW",0.273),"BR",1.0,1.0,1.0,0.1,1.0,"#D5C4E0",5.0,False),
    "MRS": SpaceType("MRS","Meeting Small",2.96,0.416,0.927,4.26,1.038,0.857,12.814,4.759,0.955,0.72,0.426,0.01,0,0.983,0.80,_a("IO",0.80),_a("ST",0.20),_a("BSR",0.20),"BR",1.0,0.5,1.0,0.1,1.0,"#B2DFDB",0,False),
    "MRM": SpaceType("MRM","Meeting Medium",4.1,0.885,0.832,5.862,1.139,0.842,24.561,8.991,0.914,0.705,0.603,0.02,0.01,0.822,0.625,_a("BSR",0.50),_a("OCW",0.25),_a("QR",0.25),"CR",0.5,0.5,1.0,0.1,0.5,"#C5E1A5",0,False),
    "MRL": SpaceType("MRL","Meeting Large",4.84,0.564,0.897,8.7,3.603,0.467,43.578,22.22,0.787,0.613,0.386,0.03,0.01,0.856,0.80,_a("BR",0.60),_a("OCW",0.40),_a("LNG",0.20),"BSR",0.5,0.1,0.5,0.1,0.5,"#FFCC80",0,False),
    "BSR": SpaceType("BSR","Brainstorm Room",3.962,0.969,0.815,5.612,1.443,0.796,23.102,10.239,0.902,0.715,0.574,0.02,0.01,0.897,0.50,_a("LNG",0.375),_a("MRM",0.375),_a("PR",0.25),"CR",0.5,0.5,1.0,0.1,0.5,"#FFE082",0,False),
    "BR":  SpaceType("BR","Boardroom",5.667,0.896,0.83,8.633,0.462,0.945,49.073,9.474,0.909,0.656,0.754,0.04,0.01,0.893,1.0,_a("LNG",0.333),_a("BSR",0.333),_a("MRM",0.333),"CR",0.5,1.0,1.0,0.5,0.5,"#D7CCC8",0,False),
    "LIB": SpaceType("LIB","Library",4.78,1.561,0.695,6.52,1.408,0.801,30.932,9.711,0.907,0.762,0.0,0.02,0.01,0.804,0.60,_a("LNG",0.60),_a("QR",0.40),_a("MRM",0.20),"BR",0.1,0.5,1.0,0.1,0.5,"#BCAAA4",0,False),
    "K":   SpaceType("K","Kitchen",5.757,2.599,0.485,8.929,3.592,0.469,54.677,43.521,0.582,0.691,0.147,0.04,0.03,0.57,0.857,_a("OCW",0.714),_a("LNG",0.571),_a("WC",0.286),"BR",0.1,0.1,0.1,0.1,0.1,"#FFAB91",0,False),
    "LNG": SpaceType("LNG","Lounge",6.029,2.194,0.567,8.643,3.816,0.435,56.604,41.729,0.60,0.74,0.463,0.04,0.05,0.359,0.714,_a("K",0.429),_a("OCW",0.429),_a("LIB",0.286),"CR",0.1,0.1,0.1,0.1,0.1,"#CE93D8",0,False),
    "ST":  SpaceType("ST","Storage",2.75,1.127,0.783,3.85,1.977,0.714,11.842,10.836,0.896,0.737,0.588,0.01,0.01,0.818,1.0,_a("QR",1.0),_a("IO",0.50),_a("BSR",0.25),"BR",0.5,0.5,0.5,0.1,0.5,"#B0BEC5",0,False),
    "PR":  SpaceType("PR","Printing Room",2.04,0.95,0.819,2.86,1.328,0.813,6.828,6.441,0.939,0.716,0.824,0.0,0,0.977,1.0,_a("QR",0.80),_a("OCW",0.40),_a("BSR",0.20),"BR",0.5,0.5,1.0,0.5,1.0,"#90A4AE",0,False),
    "WC":  SpaceType("WC","Toilet/WC",4.143,0.925,0.824,7.029,1.975,0.715,27.279,8.76,0.916,0.626,0.257,0.02,0.01,0.875,0.714,_a("CR",0.429),_a("QR",0.286),_a("K",0.286),"BR",0.5,0.5,1.0,0.1,0.5,"#80DEEA",0,False),
    "CR":  SpaceType("CR","Cleaners Room",0.967,0.058,1.0,1.3,0.1,1.0,1.253,0.05,1.0,0.748,0.717,0.0,0,1.0,1.0,_a("WC",1.0),None,None,"BR",1.0,1.0,1.0,0.5,1.0,"#E0E0E0",0,False),
    "MR":  SpaceType("MR","Mechanical Room",2.0,0.566,0.897,3.65,0.354,0.961,7.2,1.358,0.987,0.558,0.305,0.01,0,0.951,0.50,_a("WC",1.0),_a("ST",0.50),None,"BR",0.5,1.0,1.0,0.1,1.0,"#CFD8DC",0,False),
}

# Default adjacency matrix from Thesis_Brief_FINAL.docx
DEFAULT_ADJACENCY = {
    "REC":{"IO":1,"TPO":2,"OCW":2,"QR":1,"MRS":1,"MRM":1,"MRL":1,"BSR":1,"BR":1,"LIB":1,"K":-1,"LNG":1,"ST":-1,"PR":-1,"WC":1,"CR":-1,"MR":-1},
    "IO":{"REC":1,"TPO":2,"OCW":3,"QR":2,"MRS":3,"MRM":1,"MRL":1,"BSR":1,"BR":-1,"LIB":2,"K":-1,"LNG":1,"ST":2,"PR":1,"WC":1,"CR":-1,"MR":-1},
    "TPO":{"REC":2,"IO":2,"OCW":2,"QR":1,"MRS":1,"MRM":1,"MRL":1,"BSR":1,"BR":1,"LIB":1,"K":1,"LNG":1,"ST":-1,"PR":0,"WC":0,"CR":0,"MR":0},
    "OCW":{"REC":2,"IO":3,"TPO":2,"QR":1,"MRS":1,"MRM":1,"MRL":2,"BSR":1,"BR":-1,"LIB":1,"K":3,"LNG":2,"ST":0,"PR":2,"WC":2,"CR":-1,"MR":0},
    "QR":{"REC":1,"IO":2,"TPO":1,"OCW":1,"MRS":1,"MRM":0,"MRL":-1,"BSR":-1,"BR":-1,"LIB":2,"K":-1,"LNG":-1,"ST":3,"PR":3,"WC":1,"CR":-1,"MR":-1},
    "MRS":{"REC":1,"IO":3,"TPO":1,"OCW":1,"QR":1,"MRM":2,"MRL":1,"BSR":1,"BR":1,"LIB":1,"K":-1,"LNG":1,"ST":1,"PR":1,"WC":0,"CR":0,"MR":0},
    "MRM":{"REC":1,"IO":1,"TPO":1,"OCW":1,"QR":0,"MRS":2,"MRL":1,"BSR":2,"BR":1,"LIB":1,"K":1,"LNG":2,"ST":0,"PR":1,"WC":-1,"CR":0,"MR":0},
    "MRL":{"REC":1,"IO":1,"TPO":1,"OCW":2,"QR":-1,"MRS":1,"MRM":1,"BSR":1,"BR":3,"LIB":1,"K":1,"LNG":2,"ST":-1,"PR":1,"WC":1,"CR":-1,"MR":-1},
    "BSR":{"REC":1,"IO":1,"TPO":1,"OCW":1,"QR":-1,"MRS":1,"MRM":2,"MRL":1,"BR":1,"LIB":1,"K":1,"LNG":2,"ST":0,"PR":1,"WC":-1,"CR":0,"MR":0},
    "BR":{"REC":1,"IO":-1,"TPO":1,"OCW":-1,"QR":-1,"MRS":1,"MRM":1,"MRL":3,"BSR":1,"LIB":1,"K":1,"LNG":2,"ST":-1,"PR":-1,"WC":-1,"CR":-1,"MR":-1},
    "LIB":{"REC":1,"IO":2,"TPO":1,"OCW":1,"QR":2,"MRS":1,"MRM":1,"MRL":1,"BSR":1,"BR":1,"K":1,"LNG":3,"ST":1,"PR":1,"WC":1,"CR":-1,"MR":-1},
    "K":{"REC":-1,"IO":-1,"TPO":1,"OCW":3,"QR":-1,"MRS":-1,"MRM":1,"MRL":1,"BSR":1,"BR":1,"LIB":1,"LNG":2,"ST":2,"PR":2,"WC":2,"CR":2,"MR":1},
    "LNG":{"REC":1,"IO":1,"TPO":1,"OCW":2,"QR":-1,"MRS":1,"MRM":2,"MRL":2,"BSR":2,"BR":2,"LIB":3,"K":2,"ST":-1,"PR":1,"WC":2,"CR":-1,"MR":-1},
    "ST":{"REC":-1,"IO":2,"TPO":-1,"OCW":0,"QR":3,"MRS":1,"MRM":0,"MRL":-1,"BSR":0,"BR":-1,"LIB":1,"K":2,"LNG":-1,"PR":2,"WC":1,"CR":2,"MR":2},
    "PR":{"REC":-1,"IO":1,"TPO":0,"OCW":2,"QR":3,"MRS":1,"MRM":1,"MRL":1,"BSR":1,"BR":-1,"LIB":1,"K":2,"LNG":1,"ST":2,"WC":1,"CR":1,"MR":1},
    "WC":{"REC":1,"IO":1,"TPO":0,"OCW":2,"QR":1,"MRS":0,"MRM":-1,"MRL":1,"BSR":-1,"BR":-1,"LIB":1,"K":2,"LNG":2,"ST":1,"PR":1,"CR":3,"MR":3},
    "CR":{"REC":-1,"IO":-1,"TPO":0,"OCW":-1,"QR":-1,"MRS":0,"MRM":0,"MRL":-1,"BSR":0,"BR":-1,"LIB":-1,"K":2,"LNG":-1,"ST":2,"PR":1,"WC":3,"MR":1},
    "MR":{"REC":-1,"IO":-1,"TPO":0,"OCW":0,"QR":-1,"MRS":0,"MRM":0,"MRL":-1,"BSR":0,"BR":-1,"LIB":-1,"K":1,"LNG":-1,"ST":2,"PR":1,"WC":3,"CR":1},
}

def get_adjacency_matrix() -> Dict[str, Dict[str, int]]:
    return copy.deepcopy(DEFAULT_ADJACENCY)

def compute_occupancy(programme: List[dict], floor_area: float) -> dict:
    """Compute occupancy metrics from programme."""
    total_people = 0
    breakdown = []
    for entry in programme:
        code = entry["code"]
        count = entry["count"]
        st = SPACE_TYPES.get(code)
        if not st or count <= 0:
            continue
        if st.sqm_per_person > 0:
            people = int(st.area_mean * count / st.sqm_per_person)
            total_people += people
            breakdown.append({"code": code, "name": st.name, "count": count, "people": people, "sqm_pp": st.sqm_per_person})
    sqm_per_person = floor_area / total_people if total_people > 0 else 0
    return {
        "total_people": total_people,
        "sqm_per_person": sqm_per_person,
        "floor_area": floor_area,
        "breakdown": breakdown,
    }
