#!/usr/bin/env python3
"""건물 위험도 엔드포인트 테스트"""

import json
import urllib.request

BASE = "http://localhost:8000"

COORDS = [
    ("서울시청", 37.5665, 126.9780),
    ("부산시청", 35.1796, 129.0756),
    ("대전시청", 36.3504, 127.3845),
]

def test(name, lat, lng):
    print(f"\n{'='*60}")
    print(f"  {name} ({lat}, {lng})")
    print(f"{'='*60}")
    data = json.dumps({"lat": lat, "lng": lng}).encode()
    req = urllib.request.Request(
        f"{BASE}/api/building-risk",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read())
            print(json.dumps(result, indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"  ERROR: {e}")

if __name__ == "__main__":
    # health check
    try:
        with urllib.request.urlopen(f"{BASE}/health", timeout=3) as r:
            print(f"Server: {json.loads(r.read())}")
    except Exception:
        print("Server not running. Start with: python app.py")
        exit(1)

    for name, lat, lng in COORDS:
        test(name, lat, lng)
