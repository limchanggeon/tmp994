#!/usr/bin/env python3
"""소방 지휘관 보조 시스템 — FastAPI 서버"""

import os
import sys
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "sop"))
sys.path.insert(0, str(ROOT))

from sop.sop_llm_inference import run_inference, load_env_file
from sop.sop_context import SOP_CONTEXT, RESPONSE_STAGE_GUIDE
from parser.natural_language_parser import parse_incident_report
from services.risk_analyzer import analyze_building_risk
from api.geocoding import geocode_address
from api.weather import get_current_weather, wind_speed_to_bucket

load_env_file()

app = FastAPI(title="Fire AI SOP", version="2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request models ────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    user_input: str

class BuildingRiskRequest(BaseModel):
    lat: float
    lng: float


# ── Endpoints ─────────────────────────────────────────────────

@app.get("/")
async def index():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/analyze")
async def analyze(req: AnalyzeRequest):
    """자연어 신고 → 파싱 → ML 위험도 → SOP 대응단계

    응답은 프론트엔드 비의존적 자기완결 구조.
    어떤 프론트엔드든 이 JSON만 렌더링하면 됨.
    """
    t0 = time.time()
    user_input = req.user_input.strip()
    if not user_input:
        raise HTTPException(400, "user_input 필수")

    parse_result = parse_incident_report(user_input)
    incident = parse_result.get("incident_data", {})

    # ── 주소 추출 → 지오코딩 → 기상 조회 ──
    extracted_address = parse_result.get("extracted_address")
    geo = None
    weather = None
    if extracted_address:
        geo = geocode_address(extracted_address)
    if geo:
        weather = get_current_weather(geo["lat"], geo["lng"])
        # 기상 데이터를 ML incident_data에 반영
        if weather:
            if "temperature" in weather:
                incident["HR_UNIT_ARTMP"] = weather["temperature"]
            if "humidity" in weather:
                incident["HR_UNIT_HUM"] = weather["humidity"]
            if "wind_speed" in weather:
                incident["HR_UNIT_WSPD_INFO"] = wind_speed_to_bucket(weather["wind_speed"])

    result = run_inference(incident)
    ml = result.get("ml", {})
    sop = result.get("sop", {})
    elapsed = round((time.time() - t0) * 1000)

    # ── 프론트 비의존 CAN Card 구조 조립 ──
    risk = ml.get("risk_probability", 0)
    can_card = _build_can_card(sop, ml, incident, elapsed)

    return {
        "status": parse_result.get("status", "success"),
        "elapsed_ms": elapsed,
        "parsing": {
            "source": parse_result.get("source", "rule_based"),
            "confidence": parse_result.get("confidence", 0),
            "incident_data": {**incident, "_raw_input": user_input},
            "incident_labels": _label_incident(incident),
            "notes": parse_result.get("extraction_notes", []),
            "warnings": parse_result.get("warnings", []),
        },
        "location": {
            "extracted_address": extracted_address,
            "geocoded": geo is not None,
            "lat": geo["lat"] if geo else None,
            "lng": geo["lng"] if geo else None,
            "full_address": geo["full_address"] if geo else None,
        },
        "weather": weather,
        "ml": ml,
        "sop": sop,
        "can_card": can_card,
    }


def _label_incident(inc: dict) -> dict:
    """incident_data 중 기본 8개 피처만 한국어 라벨·단위를 붙여 반환.
    파생 피처(NIGHT_FLAG 등)는 제외 — 프론트에서 루프만 돌리면 표 렌더링 가능."""
    LABELS = {
        "BLDG_STRCTR_NM": ("건물 구조", ""),
        "GRND_NOFL": ("지상 층수", "층"),
        "UDGD_NOFL": ("지하 층수", "층"),
        "BLDG_GFA": ("연면적", "m²"),
        "BTTM_AREA": ("바닥면적", "m²"),
        "HR_UNIT_WSPD_INFO": ("풍속", ""),
        "HR_UNIT_HUM": ("습도", "%"),
        "HR_UNIT_ARTMP": ("기온", "°C"),
        "FIRE_MONTH": ("발생 월", "월"),
        "FIRE_HOUR": ("발생 시", "시"),
        "DOW_NM": ("요일", ""),
        "FIRE_TYPE_NM": ("화재유형", ""),
        "FCLT_PLC_LCLSF_NM": ("시설장소(대)", ""),
        "FCLT_PLC_MCLSF_NM": ("시설장소(중)", ""),
        "IGTN_HTSRC_NM": ("발화열원", ""),
        "IGTN_DMNT_LCLSF_NM": ("발화물질", ""),
        "MUB_YN": ("다중이용업소", ""),
    }
    result = {}
    for key in LABELS:
        if key in inc:
            label, unit = LABELS[key]
            result[key] = {"label": label, "value": inc[key], "unit": unit}
    return result


def _build_can_card(sop: dict, ml: dict, inc: dict, elapsed: int) -> dict:
    """CAN Card (Conditions / Actions / Needs) — 프론트 비의존 구조.

    프론트는 이 dict만 렌더링하면 CAN Card 완성.
    """
    risk = ml.get("risk_probability", 0)
    stage = sop.get("response_stage", 0)
    ood = ml.get("ood", {})

    # ── Conditions (상황) ──
    conditions = []
    conditions.append({
        "tag": "ML",
        "text": f"화재 위험도 {risk*100:.1f}% — {'고위험' if risk > 0.5 else '저위험'}",
    })
    if inc.get("BLDG_STRCTR_NM"):
        conditions.append({"tag": "구조", "text": f"건물구조: {inc['BLDG_STRCTR_NM']}"})
    floors = inc.get("GRND_NOFL", 0)
    if isinstance(floors, str):
        floors = int(floors) if floors.isdigit() else 0
    if floors >= 15:
        conditions.append({"tag": "위험", "text": f"고층건물 {floors}층 — 수직 연소 확대 우려"})
    wind = str(inc.get("HR_UNIT_WSPD_INFO", ""))
    if "12" in wind:
        conditions.append({"tag": "기상", "text": "극강풍 — 연소 확대 가속"})
    elif "9" in wind:
        conditions.append({"tag": "기상", "text": "강풍 — 연소 확대 주의"})
    if sop.get("reason"):
        conditions.append({"tag": "SOP", "text": sop["reason"]})
    if ood.get("is_ood"):
        for w in ood.get("warnings", []):
            conditions.append({"tag": "OOD", "text": w})

    # ── Actions (조치) ──
    actions = sop.get("required_actions", [])

    # ── Needs (소요) ──
    needs = []
    if sop.get("resources"):
        needs.append({"label": "자원", "value": sop["resources"]})
    if sop.get("command_level"):
        needs.append({"label": "지휘", "value": sop["command_level"]})
    refs = sop.get("sop_references") or sop.get("sop_reference") or []
    if refs:
        needs.append({"label": "SOP", "value": ", ".join(refs) if isinstance(refs, list) else str(refs)})
    needs.append({"label": "소요시간", "value": f"{elapsed}ms"})
    if sop.get("confidence"):
        needs.append({"label": "LLM 신뢰도", "value": sop["confidence"].upper()})
    if sop.get("guardrail_corrected"):
        needs.append({"label": "정합성 보정", "value": "적용됨"})
    if sop.get("disclaimer"):
        needs.append({"label": "면책", "value": sop["disclaimer"]})

    # ── Stage summary ──
    stage_colors = {1: "#22c55e", 2: "#f59e0b", 3: "#f97316", 4: "#ef4444", 5: "#dc2626"}
    stage_names = {1: "1단계 초기대응", 2: "2단계 기본출동", 3: "3단계 능동대응", 4: "4단계 광역지원", 5: "5단계 재난위기"}

    return {
        "stage": stage,
        "stage_label": stage_names.get(stage, "판정 실패"),
        "stage_color": stage_colors.get(stage, "#7b8ba2"),
        "stage_kr": sop.get("stage_kr", ""),
        "source": sop.get("source", ""),
        "conditions": conditions,
        "actions": actions,
        "needs": needs,
    }


@app.post("/api/building-risk")
async def building_risk(req: BuildingRiskRequest):
    """좌표 기반 건물 위험도 분석 (V-WORLD + 소방용수시설)"""
    return analyze_building_risk(req.lat, req.lng)


@app.get("/api/sop-context")
async def sop_context():
    """SOP 문서 뷰어용 — SOP 101-110 컨텍스트 + 대응단계 기준 반환"""
    return {
        "sop_context": SOP_CONTEXT.strip(),
        "response_stage_guide": RESPONSE_STAGE_GUIDE.strip(),
    }


# ── Static files (fallback for JS/CSS/images) ────────────────
app.mount("/static", StaticFiles(directory=str(ROOT / "frontend")), name="static")


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    print(f"  Fire AI SOP @ http://localhost:{port}")
    print(f"  Model: {os.getenv('OLLAMA_MODEL', 'qwen3:8b')}")
    uvicorn.run(app, host="0.0.0.0", port=port)
