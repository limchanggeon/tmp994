"""V-World WFS lt_c_spbd (도로명주소건물) 레이어에서 건물 정보 조회"""

import math
import os
import requests

_WFS_ENDPOINT = "https://api.vworld.kr/req/wfs"
_BBOX_OFFSET = 0.002
_MAX_DIST = 0.001  # 약 100m, 이 이상 멀면 매칭 거부


def get_building_ledger(lat: float, lng: float) -> dict | None:
    """좌표 기준 가장 가까운 건물 정보를 V-World lt_c_spbd 레이어에서 조회."""
    key = os.getenv("VWORLD_KEY", "")
    if not key:
        return None

    # EPSG:4326 WFS bbox: ymin, xmin, ymax, xmax
    bbox = f"{lat - _BBOX_OFFSET},{lng - _BBOX_OFFSET},{lat + _BBOX_OFFSET},{lng + _BBOX_OFFSET},EPSG:4326"

    try:
        resp = requests.get(
            _WFS_ENDPOINT,
            params={
                "SERVICE": "WFS",
                "VERSION": "2.0.0",
                "REQUEST": "GetFeature",
                "TYPENAME": "lt_c_spbd",
                "BBOX": bbox,
                "SRSNAME": "EPSG:4326",
                "OUTPUT": "application/json",
                "COUNT": "50",
                "KEY": key,
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return None

    features = data.get("features") or []
    print(f"[BuildingLedger] lt_c_spbd 결과: {len(features)}개")
    if not features:
        return None

    feature, dist = _nearest_feature(features, lat, lng)
    if not feature:
        return None
    if dist > _MAX_DIST:
        print(f"[BuildingLedger] 가장 가까운 건물 거리 {dist:.5f} > 임계값 {_MAX_DIST}, 매칭 거부")
        return None

    props = feature.get("properties") or {}
    print(f"[BuildingLedger] 선택: {props.get('buld_nm')} / 지상{props.get('gro_flo_co')}층")

    def _s(v):
        return str(v).strip() if v not in (None, "", 0) else None

    def _n(v):
        try:
            return float(v) if v not in (None, "") else None
        except Exception:
            return None

    # 도로명주소 조합
    sido    = _s(props.get("sido"))
    sigungu = _s(props.get("sigungu"))
    gu      = _s(props.get("gu"))
    rd_nm   = _s(props.get("rd_nm"))
    bld_no  = _s(props.get("buld_no"))

    new_plat_plc = " ".join(filter(None, [sido, sigungu, rd_nm, bld_no])) or None
    plat_plc = " ".join(filter(None, [sido, sigungu, gu])) or None

    gro = _n(props.get("gro_flo_co"))
    und = _n(props.get("und_flo_co"))

    return {
        "platPlc":       plat_plc,
        "newPlatPlc":    new_plat_plc,
        "bldNm":         _s(props.get("buld_nm")),
        "mainPurpsCdNm": None,
        "etcPurps":      None,
        "strctCdNm":     None,
        "roofCdNm":      None,
        "grndFlrCnt":    gro,
        "ugrndFlrCnt":   und,
        "archArea":      None,
        "platArea":      None,
        "totArea":       None,
        "bcRat":         None,
        "vlRat":         None,
        "hhldCnt":       None,
        "useAprDay":     None,
    }


def _nearest_feature(features: list[dict], lat: float, lng: float) -> tuple[dict | None, float]:
    def _centroid_dist(f: dict) -> float:
        geom = f.get("geometry") or {}
        coords = geom.get("coordinates") or []
        try:
            if geom.get("type") == "Point":
                return math.hypot(coords[0] - lng, coords[1] - lat)
            # Polygon or MultiPolygon: centroid of first ring
            ring = coords[0][0] if geom.get("type") == "MultiPolygon" else coords[0]
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            return math.hypot(sum(xs) / len(xs) - lng, sum(ys) / len(ys) - lat)
        except Exception:
            return float("inf")

    best = min(features, key=_centroid_dist)
    return best, _centroid_dist(best)
