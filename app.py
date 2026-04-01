#!/usr/bin/env python3
"""소방 지휘관 보조 시스템 — FastAPI 서버"""

import json
import os
import sys
import time
from pathlib import Path

from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "sop"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "server"))

from sop.sop_llm_inference import run_inference, load_env_file
from sop.sop_context import SOP_CONTEXT, RESPONSE_STAGE_GUIDE
from parser.natural_language_parser import parse_incident_report
from services.risk_analyzer import analyze_building_risk
from api.geocoding import geocode_address
from api.weather import get_current_weather, wind_speed_to_bucket
from api.similar_cases import find_similar
from api.building_ledger import get_building_ledger
from db import db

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
    address: Optional[str] = None  # 오디오 파이프라인에서 명시적 주소 전달 시 사용

class BuildingRiskRequest(BaseModel):
    lat: float
    lng: float


# ── Endpoints ─────────────────────────────────────────────────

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
    # req.address가 명시되면(오디오 업로드 폼) NLP 추출 주소보다 우선
    extracted_address = req.address or parse_result.get("extracted_address")
    geo = None
    weather = None
    if extracted_address:
        geo = geocode_address(extracted_address)
    # LLM 주소 지오코딩 실패 시 원본 입력으로 재시도 (hallucination 대비)
    if not geo and extracted_address and extracted_address != user_input:
        geo = geocode_address(user_input)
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

    similar_cases = find_similar(incident, top_k=5)

    # ── 프론트 비의존 CAN Card 구조 조립 ──
    risk = ml.get("risk_probability", 0)
    can_card = _build_can_card(sop, ml, incident, elapsed)

    response = {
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
        "similar_cases": similar_cases,
    }

    # ── DB 저장 ──────────────────────────────────────────────
    try:
        incident_id = db.insert_incident(
            reporter_text=user_input,
            address=geo["full_address"] if geo else extracted_address,
            status="ANALYZED",
        )
        db.insert_ml_result(
            incident_id=incident_id,
            request_json=json.dumps({"user_input": user_input}, ensure_ascii=False),
            response_json=json.dumps({"ml": ml, "sop": sop}, ensure_ascii=False),
            status="OK",
        )
        db.insert_can_card(
            incident_id=incident_id,
            conditions_json=json.dumps(can_card.get("conditions", []), ensure_ascii=False),
            actions_json=json.dumps(can_card.get("actions", []), ensure_ascii=False),
            needs_json=json.dumps(can_card.get("needs", []), ensure_ascii=False),
            priority="HIGH" if risk >= 0.7 else "MEDIUM" if risk >= 0.5 else "LOW",
            risk_score=int(risk * 100),
            rationale=sop.get("reason", ""),
            llm_used=1 if sop.get("source") == "llm_sop" else 0,
        )
        db.insert_analysis_log(
            incident_id=incident_id,
            stage="ANALYZED",
            output_json=json.dumps({"risk": risk, "stage": sop.get("response_stage"), "elapsed_ms": elapsed}, ensure_ascii=False),
            latency_ms=elapsed,
            status="OK",
        )
        response["incident_id"] = incident_id
    except Exception as e:
        print(f"[DB] 저장 실패 (분석 결과는 정상 반환): {e}")

    return response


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


@app.get("/api/incidents")
async def list_incidents(limit: int = 20):
    """최근 분석 이력 목록 반환"""
    import sqlite3
    try:
        conn = sqlite3.connect(db.db_file)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """SELECT i.id, i.reporter_text, i.address, i.status, i.created_at,
                      c.risk_score, c.priority, c.rationale
               FROM incidents i
               LEFT JOIN can_cards c ON c.incident_id = i.id
                 AND c.id = (SELECT MAX(id) FROM can_cards WHERE incident_id = i.id)
               ORDER BY i.id DESC LIMIT ?""",
            (limit,)
        ).fetchall()
        conn.close()
        return {"incidents": [dict(r) for r in rows], "total": len(rows)}
    except Exception as e:
        raise HTTPException(500, f"이력 조회 실패: {e}")


@app.get("/api/incidents/{incident_id}")
async def get_incident(incident_id: int):
    """특정 분석 이력 상세 조회"""
    incident = db.get_incident(incident_id)
    if not incident:
        raise HTTPException(404, "해당 incident_id 없음")
    return {
        "incident": incident,
        "ml_result": db.get_latest_ml_result(incident_id),
        "can_card": db.get_latest_can_card(incident_id),
        "entities": db.get_extracted_entities(incident_id),
        "timeline": db.get_timeline(incident_id),
    }


@app.post("/api/building-risk")
async def building_risk(req: BuildingRiskRequest):
    """좌표 기반 건물 위험도 분석 (V-WORLD + 소방용수시설)"""
    return analyze_building_risk(req.lat, req.lng)


@app.get("/api/cctv")
async def get_cctv(lat: float, lng: float, radius_km: float = 20.0):
    """좌표 기반 주변 도로 CCTV 목록 반환 (ITS 국가교통정보센터, 거리순 정렬)"""
    import math as _math
    api_key = os.getenv("ITS_API_KEY")
    if not api_key:
        raise HTTPException(500, "ITS_API_KEY 미설정")

    delta = radius_km / 111.0
    params = {
        "apiKey": api_key,
        "type": "ex",
        "cctvType": "4",
        "minX": str(lng - delta),
        "maxX": str(lng + delta),
        "minY": str(lat - delta),
        "maxY": str(lat + delta),
        "getType": "json",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0, verify=False) as client:
            resp = await client.get("https://openapi.its.go.kr:9443/cctvInfo", params=params)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("response", {}).get("data", []) or []
        cctvs = []
        for c in items:
            if not c.get("cctvurl"):
                continue
            clat = float(c.get("coordy") or lat)
            clng = float(c.get("coordx") or lng)
            dist = _math.sqrt((clat - lat) ** 2 + (clng - lng) ** 2) * 111.0
            cctvs.append({
                "name": c.get("cctvname", ""),
                "url": c.get("cctvurl", ""),
                "format": c.get("cctvformat", ""),
                "resolution": c.get("cctvresolution", ""),
                "lat": clat,
                "lng": clng,
                "distance_km": round(dist, 2),
            })
        cctvs.sort(key=lambda x: x["distance_km"])
        return {"count": len(cctvs), "cctvs": cctvs}
    except Exception as e:
        raise HTTPException(502, f"CCTV API 호출 실패: {e}")


@app.post("/api/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    language: str = Form("ko"),
):
    """프론트엔드 음성 파일 → STT 서버(9000) 중계"""
    stt_url = os.getenv("STT_SERVER_URL", "http://localhost:9000")
    audio_bytes = await file.read()
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{stt_url}/api/stt/upload",
                files={"audio": (file.filename or "audio.wav", audio_bytes, file.content_type or "audio/wav")},
                data={"language": language},
            )
        resp.raise_for_status()
        data = resp.json()
        return {"text": data.get("text", ""), "language": data.get("language", language)}
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"STT 서버 오류: {e.response.text}")
    except Exception as e:
        raise HTTPException(502, f"STT 서버 연결 실패: {e}")


@app.get("/api/map-config")
async def map_config():
    """프론트엔드용 지도 설정 (VWORLD_KEY)"""
    return {"vworld_key": os.getenv("VWORLD_KEY", "")}


class BuildingLedgerRequest(BaseModel):
    lat: float
    lng: float


@app.post("/api/building-ledger")
async def building_ledger(req: BuildingLedgerRequest):
    """좌표 → 건축물대장 표제부 조회"""
    import traceback
    try:
        result = get_building_ledger(req.lat, req.lng)
        if result is None:
            print(f"[BuildingLedger] None 반환 - lat={req.lat}, lng={req.lng}")
            raise HTTPException(404, "건축물대장 정보 없음")
        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"[BuildingLedger] 예외: {e}\n{traceback.format_exc()}")
        raise HTTPException(500, str(e))


@app.get("/api/sop-context")
async def sop_context():
    """SOP 문서 뷰어용 — SOP 101-110 컨텍스트 + 대응단계 기준 반환"""
    return {
        "sop_context": SOP_CONTEXT.strip(),
        "response_stage_guide": RESPONSE_STAGE_GUIDE.strip(),
    }


# ── Static files (fallback for JS/CSS/images) ────────────────


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    print(f"  Fire AI SOP @ http://localhost:{port}")
    print(f"  Model: {os.getenv('OLLAMA_MODEL', 'qwen3:8b')}")
    uvicorn.run(app, host="0.0.0.0", port=port)
