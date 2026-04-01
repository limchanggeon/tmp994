"""신고 오디오 기반 백엔드 API (STT -> ML/LLM -> 저장 -> 프론트 조회)"""

import os
import json
import uuid
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn

# 프로젝트 루트의 config/.env 우선 로딩
_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT / "config" / ".env", override=True)
load_dotenv(override=False)  # 로컬 .env fallback

from db import db
from stt_service import transcribe_audio
from ml_service import forward_to_ml_service, normalize_can_card

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./data/uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Fire Command & Control Backend",
    description="오디오 신고 STT/ML 처리 API",
    version="3.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


def _parse_json_or_none(raw: Optional[str]):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return raw


def _save_can_card_and_entities(incident_id: int, can_card: dict):
    db.insert_can_card(
        incident_id,
        conditions_json=json.dumps(can_card.get("conditions", []), ensure_ascii=False),
        actions_json=json.dumps(can_card.get("actions", []), ensure_ascii=False),
        needs_json=json.dumps(can_card.get("needs", []), ensure_ascii=False),
        sop_json=json.dumps(can_card.get("sopChecklist", []), ensure_ascii=False),
        priority=can_card.get("priority", "MEDIUM"),
        risk_score=can_card.get("riskScore"),
        rationale=can_card.get("rationale"),
        llm_used=can_card.get("llmUsed", 1)
    )

    db.insert_extracted_entity(incident_id, "priority", str(can_card.get("priority", "MEDIUM")), source="ml_service")
    db.insert_extracted_entity(incident_id, "riskScore", str(can_card.get("riskScore", "")), source="ml_service")
    db.insert_extracted_entity(incident_id, "rationale", str(can_card.get("rationale", "")), source="ml_service")


@app.get("/api/health")
async def health_check():
    return {
        "ok": True,
        "service": "ai-fire-command-backend",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/reports/audio")
async def create_report_from_audio(
    audio: UploadFile = File(...),
    address: Optional[str] = Form(None),
    language: str = Form("ko"),
    send_to_ml: bool = Form(True)
):
    """오디오 신고 업로드 -> STT 저장 -> ML 전송(선택)"""
    if not audio or not audio.file:
        raise HTTPException(status_code=400, detail="audio 파일이 필요합니다.")

    incident_id = None
    try:
        incident_id = db.insert_incident(
            reporter_text=None,
            address=address,
            status="RECEIVED"
        )

        audio_bytes = await audio.read()
        if not audio_bytes:
            raise HTTPException(status_code=400, detail="업로드된 파일이 비어 있습니다.")

        extension = Path(audio.filename or "audio.wav").suffix or ".wav"
        stored_name = f"incident_{incident_id}_{uuid.uuid4().hex}{extension}"
        stored_path = UPLOAD_DIR / stored_name
        stored_path.write_bytes(audio_bytes)

        db.insert_incident_file(
            incident_id=incident_id,
            original_name=audio.filename or stored_name,
            stored_name=stored_name,
            file_path=str(stored_path),
            mime_type=audio.content_type,
            file_size=len(audio_bytes)
        )

        db.insert_analysis_log(
            incident_id,
            stage="FILE_SAVED",
            input_json=json.dumps({"fileName": audio.filename, "size": len(audio_bytes)}, ensure_ascii=False),
            status="OK"
        )

        stt_result = await transcribe_audio(
            audio_buffer=audio_bytes,
            file_name=audio.filename or "audio.wav",
            mime_type=audio.content_type or "audio/wav",
            language=language
        )
        transcript = stt_result.get("transcript", "").strip()
        if not transcript:
            raise Exception("STT 결과 텍스트가 비어 있습니다.")

        db.insert_stt_chunk(
            incident_id=incident_id,
            seq=1,
            transcript_text=transcript,
            is_final=True,
            source="stt_service"
        )
        db.update_incident_transcript(incident_id, transcript)
        db.update_incident_status(incident_id, "STT_DONE")

        db.insert_analysis_log(
            incident_id,
            stage="STT_DONE",
            output_json=json.dumps({"transcript": transcript}, ensure_ascii=False),
            status="OK"
        )

        ml_requested = False
        ml_saved = False
        if send_to_ml:
            ml_requested = True
            try:
                ml_data = await forward_to_ml_service(incident_id, transcript, address)
                db.insert_ml_result(
                    incident_id=incident_id,
                    request_json=json.dumps(ml_data.get("request"), ensure_ascii=False),
                    response_json=json.dumps(ml_data.get("response"), ensure_ascii=False),
                    status="OK"
                )

                can_card = ml_data.get("can_card")
                if can_card:
                    _save_can_card_and_entities(incident_id, can_card)
                    db.update_incident_status(incident_id, "ANALYZED")
                    ml_saved = True
                else:
                    db.update_incident_status(incident_id, "ML_REQUESTED")
            except Exception as e:
                db.insert_ml_result(
                    incident_id=incident_id,
                    request_json=json.dumps({"incident_id": incident_id, "transcript": transcript, "address": address}, ensure_ascii=False),
                    response_json=None,
                    status="ERROR",
                    error_message=str(e)
                )
                db.update_incident_status(incident_id, "ML_FORWARD_FAILED")

        return {
            "incidentId": incident_id,
            "status": db.get_incident(incident_id).get("status"),
            "transcript": transcript,
            "mlRequested": ml_requested,
            "mlSaved": ml_saved
        }

    except HTTPException:
        if incident_id:
            db.update_incident_status(incident_id, "FAILED")
        raise
    except Exception as e:
        logger.error(f"오디오 신고 처리 실패: {e}", exc_info=True)
        if incident_id:
            db.update_incident_status(incident_id, "FAILED")
        raise HTTPException(status_code=500, detail=f"오디오 신고 처리 실패: {str(e)}")


@app.post("/api/ml/callback/{incident_id}")
async def ml_callback(incident_id: int, request: Request):
    """외부 ML/LLM 서버의 분석 완료 콜백 수신"""
    incident = db.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="신고 정보를 찾을 수 없습니다.")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="JSON 바디가 필요합니다.")

    try:
        can_card = normalize_can_card(payload)
        db.insert_ml_result(
            incident_id=incident_id,
            request_json=None,
            response_json=json.dumps(payload, ensure_ascii=False),
            status="OK"
        )

        if can_card:
            _save_can_card_and_entities(incident_id, can_card)
            db.update_incident_status(incident_id, "ANALYZED")
        else:
            db.update_incident_status(incident_id, "ML_CALLBACK_RECEIVED")

        db.insert_analysis_log(
            incident_id,
            stage="ML_CALLBACK",
            output_json=json.dumps(payload, ensure_ascii=False),
            status="OK"
        )

        return {
            "ok": True,
            "incidentId": incident_id,
            "saved": True,
            "canCardSaved": bool(can_card)
        }
    except Exception as e:
        db.insert_ml_result(
            incident_id=incident_id,
            request_json=None,
            response_json=None,
            status="ERROR",
            error_message=str(e)
        )
        raise HTTPException(status_code=500, detail=f"ML 콜백 저장 실패: {str(e)}")


@app.get("/api/incidents/{incident_id}/result")
async def get_incident_result(incident_id: int):
    """프론트엔드 통합 조회: STT/파일/ML/CAN Card"""
    incident = db.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="신고 정보를 찾을 수 없습니다.")

    can_card = db.get_latest_can_card(incident_id)
    latest_ml_result = db.get_latest_ml_result(incident_id)

    if latest_ml_result:
        latest_ml_result["request_json"] = _parse_json_or_none(latest_ml_result.get("request_json"))
        latest_ml_result["response_json"] = _parse_json_or_none(latest_ml_result.get("response_json"))

    return {
        "incident": incident,
        "files": db.get_incident_files(incident_id),
        "sttChunks": db.get_stt_chunks(incident_id),
        "canCard": can_card,
        "mlResult": latest_ml_result,
        "entities": db.get_extracted_entities(incident_id),
        "timeline": db.get_timeline(incident_id)
    }


@app.get("/")
async def root():
    index_path = Path(__file__).parent / "public" / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path), media_type="text/html")

    return {
        "message": "Fire Command & Control Backend API",
        "version": "3.0.0",
        "status": "running",
        "docs": "http://localhost:3001/docs"
    }


_public_path = Path(__file__).parent / "public"
if _public_path.exists():
    app.mount("/static", StaticFiles(directory=str(_public_path)), name="static")


def main():
    logger.info("=" * 70)
    logger.info("Fire Command & Control 백엔드 API 서버 시작")
    logger.info("=" * 70)
    logger.info("백엔드 API: http://localhost:3001")
    logger.info("STT 서버: http://localhost:9000 (별도 실행 필요)")
    logger.info("=" * 70)

    port = int(os.getenv("BACKEND_PORT", 3001))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")


if __name__ == "__main__":
    main()
