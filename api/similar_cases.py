"""과거 유사사례 검색 — preprocessed_fire_data_v2.csv 기반

incident_data(현재 사고 피처)와 코사인 유사도로 top-k 사례 반환.
19만 건을 numpy 벡터화로 빠르게 검색.
"""

from pathlib import Path
import csv
import os
import pickle
import numpy as np

_CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "preprocessed_fire_data_v2.csv"
_PROJECT_DIR = Path(__file__).resolve().parent.parent

# 유사도 계산 피처 (범주형 + 수치형)
_CAT_FEATURES = [
    "BLDG_STRCTR_NM", "HR_UNIT_WSPD_INFO", "DOW_NM",
    "FIRE_TYPE_NM", "FCLT_PLC_LCLSF_NM", "FCLT_PLC_MCLSF_NM",
    "IGTN_HTSRC_NM", "IGTN_DMNT_LCLSF_NM",
]
_NUM_FEATURES = [
    "GRND_NOFL", "UDGD_NOFL", "BLDG_GFA", "BTTM_AREA",
    "HR_UNIT_HUM", "HR_UNIT_ARTMP", "FIRE_MONTH", "FIRE_HOUR",
    "NIGHT_FLAG", "HIGH_RISK_STRUCT", "COMPOSITE_RISK",
    "IS_HIGH_RISE", "LOW_HUMIDITY", "STRONG_WIND", "SEASON",
]
_ALL_FEATURES = _CAT_FEATURES + _NUM_FEATURES

_SEASON_KR = {0: "겨울", 1: "봄", 2: "여름", 3: "가을"}
_WSPD_SHORT = {
    '0~4 m/s': '약풍', '5~8 m/s': '보통풍', '9~12 m/s': '강풍',
    '13~17 m/s': '매우강풍', '18 m/s 이상': '폭풍', 'NONE': '-',
}

# 캐시
_matrix: np.ndarray | None = None
_rows: list[dict] | None = None
_norms: np.ndarray | None = None
_label_encoders: dict | None = None


def _load_encoders() -> dict:
    global _label_encoders
    if _label_encoders is not None:
        return _label_encoders
    enc_path = os.getenv("ENCODER_PATH", str(_PROJECT_DIR / "models" / "label_encoders.pkl"))
    with open(enc_path, "rb") as f:
        _label_encoders = pickle.load(f)
    return _label_encoders


def _encode_incident(incident: dict, encoders: dict) -> np.ndarray:
    """incident_data(텍스트 포함) → 수치 벡터."""
    vec = np.zeros(len(_ALL_FEATURES), dtype=np.float32)
    for i, feat in enumerate(_ALL_FEATURES):
        val = incident.get(feat)
        if val is None:
            vec[i] = 0.0
            continue
        if feat in encoders:
            try:
                vec[i] = float(encoders[feat].transform([str(val)])[0])
            except Exception:
                try:
                    vec[i] = float(encoders[feat].transform(
                        encoders[feat].classes_[0:1]
                    )[0])
                except Exception:
                    vec[i] = 0.0
        else:
            try:
                vec[i] = float(val)
            except (TypeError, ValueError):
                vec[i] = 0.0
    return vec


def _load_matrix() -> tuple[np.ndarray, list[dict], np.ndarray]:
    global _matrix, _rows, _norms
    if _matrix is not None:
        return _matrix, _rows, _norms

    raw_rows = []
    with open(_CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            raw_rows.append(row)

    n = len(raw_rows)
    k = len(_ALL_FEATURES)
    mat = np.zeros((n, k), dtype=np.float32)

    for i, row in enumerate(raw_rows):
        for j, feat in enumerate(_ALL_FEATURES):
            try:
                mat[i, j] = float(row.get(feat) or 0)
            except (ValueError, TypeError):
                mat[i, j] = 0.0

    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0

    _matrix = mat
    _rows = raw_rows
    _norms = norms
    print(f"[SimilarCases] CSV 로드 완료: {n}건")
    return _matrix, _rows, _norms


def find_similar(incident: dict, top_k: int = 5) -> list[dict]:
    """incident_data 와 유사한 과거 사례 top_k 반환."""
    try:
        encoders = _load_encoders()
        q = _encode_incident(incident, encoders)
    except Exception as e:
        print(f"[SimilarCases] 인코더 로드 실패: {e} — 수치 피처만 사용")
        q = _fallback_vector(incident)

    mat, rows, norms = _load_matrix()

    q_norm = np.linalg.norm(q)
    if q_norm == 0:
        return []

    scores = (mat @ q) / (norms.ravel() * q_norm)
    top_idx = np.argpartition(scores, -top_k)[-top_k:]
    top_idx = top_idx[np.argsort(scores[top_idx])[::-1]]

    return [_format_case(rows[idx], rank + 1, float(scores[idx])) for rank, idx in enumerate(top_idx)]


def _fallback_vector(incident: dict) -> np.ndarray:
    """인코더 없을 때 수치 피처만으로 벡터 생성."""
    vec = np.zeros(len(_ALL_FEATURES), dtype=np.float32)
    for i, feat in enumerate(_ALL_FEATURES):
        if feat in _NUM_FEATURES:
            try:
                vec[i] = float(incident.get(feat) or 0)
            except (TypeError, ValueError):
                vec[i] = 0.0
    return vec


def _decode(encoders: dict, col: str, encoded_val: str) -> str:
    """인코딩된 숫자값 → 원본 텍스트."""
    enc = encoders.get(col)
    if enc is None:
        return str(encoded_val)
    try:
        idx = int(float(encoded_val))
        return str(enc.classes_[idx])
    except Exception:
        return str(encoded_val)


def _format_case(row: dict, rank: int, similarity: float) -> dict:
    encoders = _load_encoders() if _label_encoders is not None else {}

    risk = int(_flt(row.get("RISK_LABEL", 0)))
    floors = int(_flt(row.get("GRND_NOFL", 0)))
    basement = int(_flt(row.get("UDGD_NOFL", 0)))
    season_idx = int(_flt(row.get("SEASON", -1)))
    season = _SEASON_KR.get(season_idx, "-")
    night = bool(_flt(row.get("NIGHT_FLAG", 0)))
    composite = int(_flt(row.get("COMPOSITE_RISK", 0)))
    high_risk = bool(_flt(row.get("HIGH_RISK_STRUCT", 0)))
    is_high_rise = bool(_flt(row.get("IS_HIGH_RISE", 0)))
    strong_wind = bool(_flt(row.get("STRONG_WIND", 0)))
    low_humidity = bool(_flt(row.get("LOW_HUMIDITY", 0)))

    struct = _decode(encoders, "BLDG_STRCTR_NM", row.get("BLDG_STRCTR_NM", ""))
    fire_type = _decode(encoders, "FIRE_TYPE_NM", row.get("FIRE_TYPE_NM", ""))
    facility = _decode(encoders, "FCLT_PLC_LCLSF_NM", row.get("FCLT_PLC_LCLSF_NM", ""))
    wspd_raw = _decode(encoders, "HR_UNIT_WSPD_INFO", row.get("HR_UNIT_WSPD_INFO", ""))
    wind = _WSPD_SHORT.get(wspd_raw, wspd_raw)

    # 요약 텍스트 (카드 한 줄 표시용)
    parts = []
    if floors > 0:
        parts.append(f"지상{floors}층")
    if basement > 0:
        parts.append(f"지하{basement}층")
    parts.append(fire_type)
    parts.append(facility)
    if season != "-":
        parts.append(season)
    if night:
        parts.append("야간")
    if high_risk or is_high_rise:
        parts.append("고위험구조")

    # 위험 요소 태그
    flags = []
    if high_risk:
        flags.append("고위험구조")
    if is_high_rise:
        flags.append("고층")
    if composite:
        flags.append("복합위험")
    if strong_wind:
        flags.append("강풍")
    if low_humidity:
        flags.append("저습도")
    if night:
        flags.append("야간")

    return {
        "id": f"CASE-{rank:02d}",
        "similarity": round(max(0.0, min(1.0, similarity)), 3),
        "risk_label": "고위험" if risk else "저위험",
        "risk_level": risk,
        "text": " / ".join(parts) if parts else "유사 사례",
        "struct": struct,
        "fire_type": fire_type,
        "facility": facility,
        "floors": floors,
        "basement": basement,
        "season": season,
        "wind": wind,
        "is_night": night,
        "composite_risk": composite,
        "is_high_risk_struct": high_risk,
        "flags": flags,
    }


def _flt(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0
