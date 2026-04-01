"""기상청 초단기예보 API (apihub.kma.go.kr) — 좌표 → 실시간 기상 정보"""

import math
import os
from datetime import datetime, timedelta

import requests


_API_URL = "https://apihub.kma.go.kr/api/typ02/openApi/VilageFcstInfoService_2.0/getUltraSrtFcst"


def get_current_weather(lat: float, lng: float) -> dict | None:
    """좌표 기반 실시간 기상 정보 조회 (기상청 초단기예보).

    Returns:
        {
            "temperature": float,   # 기온 (°C)
            "humidity": int,        # 습도 (%)
            "wind_speed": float,    # 풍속 (m/s)
            "wind_direction": int,  # 풍향 (deg)
            "rainfall": float,     # 1시간 강수량 (mm)
            "sky": int,            # 하늘상태 (1맑음 3구름많음 4흐림)
            "rain_type": int,      # 강수형태 (0없음 1비 2비/눈 3눈 5빗방울 6빗방울눈날림 7눈날림)
        }
        또는 None
    """
    key = os.getenv("WEATHER_API_KEY", "") or os.getenv("KMA_AUTH_KEY", "")
    if not key:
        return None

    nx, ny = _latlon_to_grid(lat, lng)

    # 초단기예보: 매시 45분 이후 발표, base_time = 매시 30분
    now = datetime.now()
    if now.minute < 45:
        now = now - timedelta(hours=1)
    base_date = now.strftime("%Y%m%d")
    base_time = now.strftime("%H30")

    try:
        resp = requests.get(
            _API_URL,
            params={
                "authKey": key,
                "numOfRows": "60",
                "pageNo": "1",
                "dataType": "JSON",
                "base_date": base_date,
                "base_time": base_time,
                "nx": nx,
                "ny": ny,
            },
            timeout=5,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return None

    body = data.get("response", {}).get("body", {})
    items = body.get("items", {}).get("item", [])
    if not items:
        return None

    # 가장 가까운 예보 시각의 데이터만 추출
    result = {}
    first_fcst_time = None
    for item in items:
        fcst_time = item.get("fcstTime", "")
        if first_fcst_time is None:
            first_fcst_time = fcst_time
        if fcst_time != first_fcst_time:
            continue

        cat = item.get("category", "")
        val = item.get("fcstValue", "")
        if cat == "T1H":
            result["temperature"] = float(val)
        elif cat == "REH":
            result["humidity"] = int(float(val))
        elif cat == "WSD":
            result["wind_speed"] = float(val)
        elif cat == "VEC":
            result["wind_direction"] = int(float(val))
        elif cat == "RN1":
            result["rainfall"] = float(val) if val != "강수없음" else 0.0
        elif cat == "SKY":
            result["sky"] = int(val)
        elif cat == "PTY":
            result["rain_type"] = int(val)

    return result if result else None


def wind_speed_to_bucket(speed: float) -> str:
    """풍속(m/s)을 ML 학습 데이터 풍속 범주로 변환.

    학습 데이터 카테고리: 0~4 m/s / 5~8 m/s / 9~12 m/s / 13~17 m/s / 18 m/s 이상
    """
    if speed < 4.5:
        return "0~4 m/s"
    elif speed < 8.5:
        return "5~8 m/s"
    elif speed < 12.5:
        return "9~12 m/s"
    elif speed < 17.5:
        return "13~17 m/s"
    else:
        return "18 m/s 이상"


def _latlon_to_grid(lat: float, lng: float) -> tuple[int, int]:
    """위경도 → 기상청 격자 좌표 변환 (Lambert Conformal Conic)."""
    RE = 6371.00877
    GRID = 5.0
    SLAT1 = 30.0
    SLAT2 = 60.0
    OLON = 126.0
    OLAT = 38.0
    XO = 43
    YO = 136

    DEGRAD = math.pi / 180.0

    re = RE / GRID
    slat1 = SLAT1 * DEGRAD
    slat2 = SLAT2 * DEGRAD
    olon = OLON * DEGRAD
    olat = OLAT * DEGRAD

    sn = math.tan(math.pi * 0.25 + slat2 * 0.5) / math.tan(math.pi * 0.25 + slat1 * 0.5)
    sn = math.log(math.cos(slat1) / math.cos(slat2)) / math.log(sn)
    sf = math.tan(math.pi * 0.25 + slat1 * 0.5)
    sf = (sf ** sn) * math.cos(slat1) / sn
    ro = math.tan(math.pi * 0.25 + olat * 0.5)
    ro = re * sf / (ro ** sn)

    ra = math.tan(math.pi * 0.25 + lat * DEGRAD * 0.5)
    ra = re * sf / (ra ** sn)
    theta = lng * DEGRAD - olon
    if theta > math.pi:
        theta -= 2.0 * math.pi
    if theta < -math.pi:
        theta += 2.0 * math.pi
    theta *= sn

    x = ra * math.sin(theta) + XO + 0.5
    y = ro - ra * math.cos(theta) + YO + 0.5

    return int(x), int(y)
