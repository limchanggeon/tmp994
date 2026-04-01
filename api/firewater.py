"""전국 소방용수시설 — 공공데이터포털 API + 로컬 CSV 폴백

우선순위:
  1. 공공데이터포털 전국소방용수시설표준데이터 API (FIREWATER_API_KEY)
  2. 로컬 CSV 폴백 (소방청_소방용수시설_20240207.csv)
"""

import csv
import math
import os
import requests
from pathlib import Path

_CSV_PATH = Path(__file__).resolve().parent.parent / "소방청_소방용수시설_20240207.csv"
_API_URL  = "https://api.data.go.kr/openapi/tn_pubr_public_ffus_wtrcns_api"

_cache: list[dict] | None = None


# ── 공공데이터 API ────────────────────────────────────────────

def _fetch_api(lat: float, lng: float, radius_m: float) -> list[dict] | None:
    key = os.getenv("FIREWATER_API_KEY", "")
    if not key:
        return None

    offset = radius_m / 111_000 + 0.002
    try:
        resp = requests.get(
            _API_URL,
            params={
                "serviceKey": key,
                "pageNo":     "1",
                "numOfRows":  "50",
                "type":       "json",
                "latitude":   str(lat),
                "longitude":  str(lng),
                "radius":     str(int(radius_m)),
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return None

    try:
        items = (
            data.get("response", {})
            .get("body", {})
            .get("items", {})
            .get("item", [])
        )
        if isinstance(items, dict):
            items = [items]
    except Exception:
        return None

    results = []
    for it in items:
        h_lat = _float(it.get("latitude") or it.get("wtrcnsLat"))
        h_lng = _float(it.get("longitude") or it.get("wtrcnsLng"))
        if not h_lat or not h_lng:
            continue
        dist = haversine(lat, lng, h_lat, h_lng)
        if dist > radius_m:
            continue
        results.append({
            "latitude":    h_lat,
            "longitude":   h_lng,
            "fcltySeCode": str(it.get("fcltySeCode") or "").strip(),
            "safeCnterNm": str(it.get("safeCnterNm") or "").strip(),
            "waterPressr": str(it.get("waterPressr") or "").strip(),
            "ctprvnNm":    str(it.get("ctprvnNm") or "").strip(),
            "signguNm":    str(it.get("signguNm") or "").strip(),
            "rdnmadr":     str(it.get("rdnmadr") or "").strip(),
            "distance_m":  round(dist, 1),
        })
    results.sort(key=lambda h: h["distance_m"])
    return results or None


# ── 로컬 CSV 폴백 ─────────────────────────────────────────────

def _load_csv() -> list[dict]:
    global _cache
    if _cache is not None:
        return _cache
    rows = []
    try:
        f_obj = open(_CSV_PATH, encoding="utf-8-sig")
    except FileNotFoundError:
        print(f"[Firewater] CSV 없음 ({_CSV_PATH})")
        _cache = rows
        return rows
    with f_obj as f:
        reader = csv.DictReader(f)
        for row in reader:
            h_lat = _float(row.get("위도"))
            h_lng = _float(row.get("경도"))
            if not h_lat or not h_lng:
                continue
            rows.append({
                "latitude":    h_lat,
                "longitude":   h_lng,
                "fcltySeCode": (row.get("시설유형코드") or "").strip(),
                "safeCnterNm": (row.get("안전센터명") or "").strip(),
                "waterPressr": (row.get("출수압력") or "").strip(),
                "ctprvnNm":    (row.get("시도명") or "").strip(),
                "signguNm":    (row.get("시군구명") or "").strip(),
                "rdnmadr":     (row.get("소재지도로명주소") or "").strip(),
            })
    _cache = rows
    print(f"[Firewater] CSV 로드: {len(rows)}건")
    return rows


def _search_csv(lat: float, lng: float, radius_m: float) -> list[dict]:
    data   = _load_csv()
    offset = radius_m / 111_000 + 0.002
    results = []
    for row in data:
        h_lat, h_lng = row["latitude"], row["longitude"]
        if not (lat - offset <= h_lat <= lat + offset and lng - offset <= h_lng <= lng + offset):
            continue
        dist = haversine(lat, lng, h_lat, h_lng)
        if dist <= radius_m:
            results.append({**row, "distance_m": round(dist, 1)})
    results.sort(key=lambda h: h["distance_m"])
    return results


# ── 공개 인터페이스 ────────────────────────────────────────────

def search_hydrants(lat: float, lng: float, radius_m: float = 500) -> list[dict]:
    """주어진 좌표 주변 소화전 목록 (API 우선, CSV 폴백)."""
    result = _fetch_api(lat, lng, radius_m)
    if result is not None:
        return result
    return _search_csv(lat, lng, radius_m)


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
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
