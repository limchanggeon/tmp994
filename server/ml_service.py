"""ML/LLM 서버 연동 모듈"""
import httpx
import os
from typing import Optional, Dict, Any

def normalize_can_card(payload: Dict[str, Any]) -> Optional[dict]:
    """다양한 ML 응답 포맷을 can_card 형태로 정규화"""
    if not isinstance(payload, dict):
        return None

    can_card = payload.get("can_card") if isinstance(payload.get("can_card"), dict) else None
    if can_card and "conditions" in can_card:
        return can_card

    # payload 자체가 can card일 수 있음
    if "conditions" in payload and "actions" in payload and "needs" in payload:
        return payload

    ml_result = payload.get("ml", {}) if isinstance(payload.get("ml"), dict) else {}
    sop_result = payload.get("sop", {}) if isinstance(payload.get("sop"), dict) else {}
    parsing = payload.get("parsing", {}) if isinstance(payload.get("parsing"), dict) else {}

    risk_prob = ml_result.get("risk_probability")
    if risk_prob is None:
        return None

    return {
        "conditions": [
            f"위험도: {int(float(risk_prob) * 100)}%",
            f"구조: {parsing.get('incident_data', {}).get('BLDG_STRCTR_NM', '미확인')}",
            f"규모: {parsing.get('incident_data', {}).get('BLDG_GFA', '미확인')}",
        ],
        "actions": sop_result.get("actions", []),
        "needs": sop_result.get("needs", []),
        "sopChecklist": sop_result.get("checklist", []),
        "priority": "HIGH" if float(risk_prob) >= 0.7 else "MEDIUM" if float(risk_prob) >= 0.5 else "LOW",
        "riskScore": int(float(risk_prob) * 100),
        "rationale": f"ML 위험도: {float(risk_prob):.2f} | SOP 단계: {sop_result.get('stage', 'standard')}",
        "llmUsed": 1
    }


async def forward_to_ml_service(incident_id: int, transcript: str, address: Optional[str] = None) -> dict:
    """STT 텍스트를 ML/LLM 서버(/api/analyze)로 전달하고 응답을 반환"""
    ml_server_url = os.getenv("ML_SERVER_URL", "http://localhost:8000/api/analyze")
    ml_timeout_ms = int(os.getenv("ML_TIMEOUT_MS", "120000"))
    if not ml_server_url:
        raise Exception("ML_SERVER_URL이 설정되지 않았습니다.")

    timeout_sec = ml_timeout_ms / 1000.0
    # app.py /api/analyze 형식: {"user_input": str, "address": str|null}
    payload = {
        "user_input": transcript,
        "address": address,
    }

    try:
        async with httpx.AsyncClient(timeout=timeout_sec) as client:
            response = await client.post(
                ml_server_url,
                json=payload
            )

            if response.status_code >= 400:
                raise Exception(f"ML/LLM 호출 실패: {response.status_code}")

            response_payload = response.json() if response.content else {}
            return {
                "request": payload,
                "response": response_payload,
                "can_card": normalize_can_card(response_payload)
            }

    except httpx.TimeoutException:
        raise Exception(f"ML/LLM 타임아웃 ({ml_timeout_ms}ms)")
    except Exception as e:
        raise Exception(f"ML/LLM 분석 실패: {str(e)}")
