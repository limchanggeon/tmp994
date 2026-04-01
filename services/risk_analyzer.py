"""건물 위험도 분석 서비스 — V-WORLD 건물 + 소방용수시설 통합"""

import math

from api.vworld import search_buildings
from api.firewater import search_hydrants, haversine


def analyze_building_risk(lat: float, lng: float) -> dict:
    """좌표 기반 건물 위험도 분석. 스펙의 응답 구조를 그대로 반환."""

    # 1) 건물 조회
    buildings = search_buildings(lat, lng)
    building = _pick_nearest(buildings, lat, lng) if buildings else None

    # 2) 소화전 조회
    hydrants = search_hydrants(lat, lng, radius_m=500)
    nearest = hydrants[0] if hydrants else None
    distance_m = nearest["distance_m"] if nearest else None

    # 3) 위험도 산출
    if building:
        risk_score = _calculate_risk_score(building, distance_m)
    else:
        risk_score = 0

    risk_level = _risk_level(risk_score)

    return {
        "building": _format_building(building) if building else None,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "nearest_hydrant": _format_hydrant(nearest) if nearest else None,
        "commander_notes": _commander_notes(building, risk_score, nearest, distance_m),
    }


# ── 점수 산출 ────────────────────────────────────────────────

def _calculate_risk_score(b: dict, hydrant_dist: float | None) -> int:
    score = 0
    floors = b.get("ground_floor_co", 0)
    if floors >= 10:
        score += 40
    elif floors >= 5:
        score += 20

    if b.get("undgrnd_floor_co", 0) > 0:
        score += 15

    if b.get("hg", 0) >= 30:
        score += 20

    if str(b.get("violt_bild", "")).upper() == "Y":
        score += 30

    if b.get("totar", 0) >= 3000:
        score += 10

    if hydrant_dist is None or hydrant_dist > 100:
        score += 20

    return min(score, 100)


def _risk_level(score: int) -> str:
    if score > 60:
        return "HIGH"
    if score >= 30:
        return "MEDIUM"
    return "LOW"


# ── 가장 가까운 건물 선택 ────────────────────────────────────

def _pick_nearest(buildings: list[dict], lat: float, lng: float) -> dict:
    """건물 목록에서 입력 좌표에 가장 가까운 의미 있는 건물 반환.

    지오코딩 좌표는 해당 건물 위에 찍히므로 기본은 '가장 가까운 건물'이 정답.
    단, 경비실·출입문·담장 등 1층+연면적 200m² 미만 소형 부속 구조물은 건너뛴다.
    건너뛴 후 남은 후보가 없으면 소형 건물을 포함해 가장 가까운 것을 반환한다.
    """

    def _is_trivial(b: dict) -> bool:
        """경비실·부속동처럼 너무 작은 구조물인지 판단."""
        floors = b.get("ground_floor_co", 0)
        area = b.get("totar", 0) or b.get("ar", 0)
        return floors <= 1 and area < 200

    scored: list[tuple[dict, float]] = []
    for b in buildings:
        # 층수·높이·면적 모두 0인 완전 빈 데이터 제외
        if b.get("ground_floor_co", 0) == 0 and b.get("hg", 0) == 0 and b.get("totar", 0) == 0:
            continue
        coords = b.get("coordinates")
        if not coords:
            continue
        clat, clng = _centroid(coords)
        if clat == 0 and clng == 0:
            continue
        d = haversine(lat, lng, clat, clng)
        scored.append((b, d))

    if not scored:
        return buildings[0]

    scored.sort(key=lambda x: x[1])  # 거리 오름차순

    # 소형 부속 구조물을 건너뛰고 가장 가까운 본 건물 선택
    for b, _ in scored:
        if not _is_trivial(b):
            return b

    # 모두 소형이면 그냥 가장 가까운 것 반환
    return scored[0][0]


def _centroid(coords) -> tuple[float, float]:
    """다층 좌표 배열에서 중심점 추출 (간단 평균)."""
    points: list[tuple[float, float]] = []
    _flatten(coords, points)
    if not points:
        return 0.0, 0.0
    avg_lng = sum(p[0] for p in points) / len(points)
    avg_lat = sum(p[1] for p in points) / len(points)
    return avg_lat, avg_lng


def _flatten(obj, out: list):
    if isinstance(obj, (list, tuple)):
        if len(obj) >= 2 and isinstance(obj[0], (int, float)) and isinstance(obj[1], (int, float)):
            out.append((float(obj[0]), float(obj[1])))
        else:
            for item in obj:
                _flatten(item, out)


# ── 포맷 ─────────────────────────────────────────────────────

def _format_building(b: dict) -> dict:
    return {
        "name": b.get("buld_nm") or "미상",
        "floors_above": b.get("ground_floor_co", 0),
        "floors_below": b.get("undgrnd_floor_co", 0),
        "height_m": b.get("hg", 0),
        "area_m2": b.get("ar", 0),
        "total_area_m2": b.get("totar", 0),
        "purpose_code": b.get("buld_prpos_code", ""),
        "is_violation": str(b.get("violt_bild", "")).upper() == "Y",
        "coordinates": b.get("coordinates", []),
    }


def _format_hydrant(h: dict) -> dict:
    return {
        "distance_m": h.get("distance_m", 0),
        "water_pressure": h.get("waterPressr") or "미확인",
        "facility_type": h.get("fcltySeCode") or "소화전",
        "center_name": h.get("safeCnterNm") or "",
    }


def _commander_notes(
    b: dict | None,
    score: int,
    hydrant: dict | None,
    dist: float | None,
) -> str:
    parts: list[str] = []
    if b:
        floors = b.get("ground_floor_co", 0)
        if floors >= 10:
            parts.append(f"고층건물({floors}층)")
        if b.get("undgrnd_floor_co", 0) > 0:
            parts.append(f"지하 {b['undgrnd_floor_co']}층")
        if str(b.get("violt_bild", "")).upper() == "Y":
            parts.append("위반건축물")
        if b.get("totar", 0) >= 3000:
            parts.append(f"대형({b['totar']:.0f}m²)")
    if hydrant and dist is not None:
        parts.append(f"인근 소화전 {dist:.0f}m")
    elif hydrant is None:
        parts.append("반경 500m 내 소화전 없음")
    if not parts:
        parts.append("건물 정보 없음")
    return ", ".join(parts)
