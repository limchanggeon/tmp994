"""전국 소방용수시설 — 로컬 CSV 기반 검색

소방청_소방용수시설_20240207.csv (약 20만 건)을 메모리에 로드한 뒤
haversine 필터링으로 반경 내 시설을 반환한다.

성능을 위해 위/경도 bbox 프리필터 후 haversine 정밀 계산.
"""

import csv
import math
from pathlib import Path

_CSV_PATH = Path(__file__).resolve().parent.parent / "소방청_소방용수시설_20240207.csv"

# 모듈 레벨 캐시 — 한 번만 로드
_cache: list[dict] | None = None


def _load_csv() -> list[dict]:
    """CSV를 읽어 위/경도가 유효한 행만 반환."""
    global _cache
    if _cache is not None:
        return _cache

    rows = []
    with open(_CSV_PATH, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lat = _float(row.get("위도"))
            lng = _float(row.get("경도"))
            if lat == 0 or lng == 0:
                continue
            rows.append({
                "latitude": lat,
                "longitude": lng,
                "fcltySeCode": (row.get("시설유형코드") or "").strip(),
                "safeCnterNm": (row.get("안전센터명") or "").strip(),
                "waterPressr": (row.get("출수압력") or "").strip(),
                "ctprvnNm": (row.get("시도명") or "").strip(),
                "signguNm": (row.get("시군구명") or "").strip(),
                "rdnmadr": (row.get("소재지도로명주소") or "").strip(),
            })
    _cache = rows
    print(f"[Firewater] CSV 로드 완료: {len(rows)}건")
    return rows


def search_hydrants(lat: float, lng: float, radius_m: float = 500) -> list[dict]:
    """주어진 좌표 주변 소화전 목록 조회 (로컬 CSV 기반)."""
    data = _load_csv()

    # bbox 프리필터 (위/경도 ±0.01도 ≈ 약 1.1km)
    offset = radius_m / 111_000 + 0.002
    lat_min, lat_max = lat - offset, lat + offset
    lng_min, lng_max = lng - offset, lng + offset

    results = []
    for row in data:
        h_lat, h_lng = row["latitude"], row["longitude"]
        if h_lat < lat_min or h_lat > lat_max or h_lng < lng_min or h_lng > lng_max:
            continue
        dist = haversine(lat, lng, h_lat, h_lng)
        if dist <= radius_m:
            results.append({
                **row,
                "distance_m": round(dist, 1),
            })

    results.sort(key=lambda h: h["distance_m"])
    return results


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """두 좌표 사이 거리(m). math 모듈만 사용."""
    R = 6_371_000
    rlat1, rlat2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlng / 2) ** 2
    )
    return R * 2 * math.asin(math.sqrt(a))


def _float(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0
