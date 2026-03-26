"""V-WORLD Geocoding + 장소검색 API — 주소/키워드 → 좌표 변환"""

import os
import re
import requests


_GEOCODE_URL = "https://api.vworld.kr/req/address"
_SEARCH_URL = "https://api.vworld.kr/req/search"

# 도로명/지번 주소 패턴 — 이 패턴에 매칭되면 "주소"로 판단
_ADDRESS_PATTERN = re.compile(
    r"(로\s*\d|길\s*\d|번길|번지|동\s+\d|리\s+\d|[시도군구]\s+\S+[로길])"
)

# V-WORLD에서 정확한 이름으로 검색이 안 되는 유명 랜드마크 → 검색 키워드 보정
_LANDMARK_ALIASES = {
    "코엑스": "코엑스 무역센터",
    "롯데타워": "잠실 롯데타워",
    "롯데월드타워": "잠실 롯데타워",
    "롯데월드": "잠실 롯데월드",
    "남산타워": "N서울타워",
    "서울타워": "N서울타워",
    "광화문": "광화문광장",
}


def geocode_address(address: str) -> dict | None:
    """주소 또는 장소명을 좌표로 변환 (V-WORLD).

    전략:
      - 도로명/지번 패턴이 보이면 → 주소 검색 우선
      - 아니면 → 장소(place) 검색 우선 (랜드마크)
      - 각각 실패 시 반대 방식으로 폴백

    Returns:
        {"lat": float, "lng": float, "full_address": str} 또는 None
    """
    key = os.getenv("VWORLD_KEY", "")
    if not key or not address:
        return None

    address = address.strip()
    is_address = bool(_ADDRESS_PATTERN.search(address))

    if is_address:
        # 주소 → 도로명 → 지번 → 장소검색
        return (
            _request_geocode(address, "ROAD", key)
            or _request_geocode(address, "PARCEL", key)
            or _search_place(address, key)
        )
    else:
        # 별칭 보정 (코엑스 → 코엑스 무역센터 등)
        search_query = _LANDMARK_ALIASES.get(address, address)

        # 랜드마크 → 장소검색 우선 → 도로명 → 지번 → 단순화 재시도
        return (
            _search_place(search_query, key)
            or (search_query != address and _search_place(address, key))
            or _request_geocode(address, "ROAD", key)
            or _request_geocode(address, "PARCEL", key)
            or _search_place_simplified(address, key)
        )


def _request_geocode(address: str, addr_type: str, key: str) -> dict | None:
    try:
        resp = requests.get(
            _GEOCODE_URL,
            params={
                "service": "address",
                "request": "getcoord",
                "version": "2.0",
                "crs": "epsg:4326",
                "address": address,
                "format": "json",
                "type": addr_type,
                "refine": "true",
                "simple": "false",
                "key": key,
            },
            timeout=5,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return None

    response = data.get("response", {})
    if response.get("status") != "OK":
        return None

    result = response.get("result")
    if not result:
        return None

    point = result.get("point", {})
    x = point.get("x")
    y = point.get("y")
    if not x or not y:
        return None

    refined = response.get("refined", {})
    full_address = refined.get("text", address)

    return {
        "lat": float(y),
        "lng": float(x),
        "full_address": full_address,
    }


def _search_place(query: str, key: str) -> dict | None:
    """V-WORLD 장소검색 API — 키워드로 장소 검색.

    여러 결과를 받아 제목이 쿼리와 가장 잘 매칭되는 항목을 우선 선택.
    """
    try:
        resp = requests.get(
            _SEARCH_URL,
            params={
                "service": "search",
                "request": "search",
                "version": "2.0",
                "crs": "epsg:4326",
                "size": "10",
                "page": "1",
                "query": query,
                "type": "place",
                "format": "json",
                "key": key,
            },
            timeout=5,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return None

    response = data.get("response", {})
    if response.get("status") != "OK":
        return None

    result = response.get("result", {})
    items = result.get("items", [])
    if not items:
        return None

    # [1] 제목 정확 일치 + 대도시 우선
    exact_matches = [it for it in items if it.get("title", "") == query]
    best = None

    if exact_matches:
        # 대도시(서울 등) 소재 항목 우선 선택
        for item in exact_matches:
            addr = item.get("address", {})
            full = f"{addr.get('road', '')} {addr.get('parcel', '')}"
            if _is_major_city(full):
                best = item
                break
        # 대도시 아니면 첫 번째 정확 일치
        if not best:
            best = exact_matches[0]

    # [2] 정확 일치 없으면 — 제목에 쿼리 포함 + 대도시 우선
    if not best:
        for item in items:
            title = item.get("title", "")
            addr = item.get("address", {})
            full = f"{title} {addr.get('road', '')} {addr.get('parcel', '')}"
            if query in title and _is_major_city(full):
                best = item
                break

    # [3] 그래도 없으면 — 제목에 쿼리 포함된 첫 항목
    if not best:
        for item in items:
            if query in item.get("title", ""):
                best = item
                break

    # [4] 최종 폴백: 첫 번째 항목
    if not best:
        best = items[0]

    return _extract_place_result(best, query)


def _search_place_simplified(address: str, key: str) -> dict | None:
    """복합 장소명 단순화 후 재시도 (예: '목원대학교 공학관' → '목원대학교')."""
    parts = re.split(r"\s+", address.strip())
    if len(parts) < 2:
        return None
    result = _search_place(parts[0], key)
    if result:
        result["full_address"] += f" ({address})"
    return result


def _extract_place_result(item: dict, query: str) -> dict | None:
    """장소검색 결과 항목에서 좌표/주소 추출."""
    point = item.get("point", {})
    x = point.get("x")
    y = point.get("y")
    if not x or not y:
        return None

    title = item.get("title", query)
    addr = item.get("address", {})
    road = addr.get("road", "")
    parcel = addr.get("parcel", "")
    full_address = road or parcel or title

    return {
        "lat": float(y),
        "lng": float(x),
        "full_address": full_address,
    }


def _is_major_city(text: str) -> bool:
    """서울/6대 광역시/세종 등 대도시 주소인지 확인."""
    major = ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종"]
    return any(city in text for city in major)
