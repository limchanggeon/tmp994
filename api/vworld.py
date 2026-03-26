"""V-WORLD GIS 건물통합 WFS API 클라이언트"""

import os
import requests


_ENDPOINT = "https://api.vworld.kr/ned/wfs/getBldgisSpceWFS"
_BBOX_OFFSET = 0.005


def search_buildings(lat: float, lng: float) -> list[dict]:
    """주어진 좌표 ±0.005도 bbox 내 건물 목록 조회."""
    key = os.getenv("VWORLD_KEY", "")
    if not key:
        return []

    bbox = f"{lat - _BBOX_OFFSET},{lng - _BBOX_OFFSET},{lat + _BBOX_OFFSET},{lng + _BBOX_OFFSET},EPSG:4326"

    try:
        resp = requests.get(
            _ENDPOINT,
            params={
                "key": key,
                "request": "GetFeature",
                "typename": "dt_d010",
                "bbox": bbox,
                "srsName": "EPSG:4326",
                "output": "application/json",
                "maxFeatures": "50",
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return []

    features = data.get("features") or []
    return [_parse_building(f) for f in features]


def _parse_building(feature: dict) -> dict:
    """WFS feature 하나를 정규화된 dict로 변환."""
    props = feature.get("properties") or {}
    geom = feature.get("geometry") or {}
    return {
        "buld_nm": props.get("buld_nm") or "",
        "ground_floor_co": _int(props.get("ground_floor_co")),
        "undgrnd_floor_co": _int(props.get("undgrnd_floor_co")),
        "hg": _float(props.get("hg")),
        "ar": _float(props.get("ar")),
        "totar": _float(props.get("totar")),
        "buld_prpos_code": props.get("buld_prpos_code") or "",
        "violt_bild": props.get("violt_bild") or "N",
        "pnu": props.get("pnu") or "",
        "coordinates": geom.get("coordinates") or [],
    }


def _int(v) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def _float(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0
