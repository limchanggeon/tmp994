import argparse
import json
import os
import pickle
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Windows cp949 콘솔에서 한글/특수문자 깨짐 방지
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import pandas as pd
from sop_rules_extended import (
    SOP_EXTENDED_RULES,
    RESPONSE_STAGES,
    calculate_response_stage,
    get_stage_metadata,
)
from sop_context import SOP_CONTEXT, RESPONSE_STAGE_GUIDE

# .env 파일 로드
def load_env_file():
    # 현재 파일 위치 기준으로 .env 찾기
    env_path = Path(__file__).resolve().parent.parent / "config" / ".env"
    if not env_path.exists():
        # 부모 디렉토리에서 찾기 (이전 구조 호환성)
        env_path = Path(__file__).resolve().parent.parent / ".env"
    
    if env_path.exists():
        with open(env_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ[key.strip()] = value.strip()

load_env_file()

# SOP 판단 결과를 3단계 코드로 고정해 불필요한 답변을 차단한다.
DECISION_ORDER = ["STANDARD_RESPONSE", "RECHECK_ONSITE", "EVACUATE_NOW"]
DECISION_KR = {
    "STANDARD_RESPONSE": "표준 대응",
    "RECHECK_ONSITE": "현장 재평가",
    "EVACUATE_NOW": "즉시 대피",
}

SOP_RULES = {
    "R1": "ML 고위험 확률 >= 0.70 이면 즉시 대피",
    "R2": "0.50 <= ML 고위험 확률 < 0.70 이면 현장 재평가",
    "R3": "ML 고위험 확률 < 0.50 이면 표준 대응",
    "R4": "가연성 높은 구조(목조/샌드위치패널조/컨테이너조)는 1단계 상향",
    "R5": "강풍(9~12 m/s 이상)은 1단계 상향",
}

CAT_COLS = [
    "BLDG_STRCTR_NM", "HR_UNIT_WSPD_INFO", "DOW_NM",
    "FIRE_TYPE_NM", "FCLT_PLC_LCLSF_NM", "FCLT_PLC_MCLSF_NM",
    "IGTN_HTSRC_NM", "IGTN_DMNT_LCLSF_NM",
]
NUM_COLS = [
    "GRND_NOFL", "UDGD_NOFL", "BLDG_GFA", "BTTM_AREA",
    "HR_UNIT_HUM", "HR_UNIT_ARTMP", "FIRE_MONTH", "FIRE_HOUR",
]
BIN_COLS = ["MUB_YN", "FIRE_INSRNC_OBLG_TRGT_YN", "ARSON_MNG_TRGT_YN"]
DERIVED_COLS = [
    "NIGHT_FLAG", "EARLY_MORNING", "PEAK_HOUR", "SEASON",
    "IS_HIGH_RISE", "SUPER_HIGH_RISE", "IS_LARGE_BUILDING", "IS_SUPER_LARGE",
    "HIGH_RISK_STRUCT", "LOW_HUMIDITY", "VERY_LOW_HUMIDITY",
    "STRONG_WIND", "EXTREME_WIND", "COMPOSITE_RISK",
]
FEATURES = CAT_COLS + NUM_COLS + BIN_COLS + DERIVED_COLS

HIGH_COMBUSTIBLE_STRUCTURES = {"목조", "샌드위치패널조", "컨테이너조"}
HIGH_WIND_BUCKETS = {"9~12 m/s", "13~17 m/s", "18 m/s 이상"}

PROJECT_DIR = Path(__file__).resolve().parent.parent

# 모듈 레벨 캐시 — 최초 1회만 로딩
_cached_model = None
_cached_label_encoders = None


def load_artifacts(model_path: str, encoder_path: str):
    with open(model_path, "rb") as f:
        model = pickle.load(f)
    with open(encoder_path, "rb") as f:
        label_encoders = pickle.load(f)
    return model, label_encoders


def _get_artifacts():
    """모델·인코더를 캐시에서 반환. 최초 호출 시에만 디스크에서 로딩."""
    global _cached_model, _cached_label_encoders
    if _cached_model is not None:
        return _cached_model, _cached_label_encoders
    model_path = os.getenv("MODEL_PATH", str(PROJECT_DIR / "models" / "xgboost_fire_model.pkl"))
    encoder_path = os.getenv("ENCODER_PATH", str(PROJECT_DIR / "models" / "label_encoders.pkl"))
    _cached_model, _cached_label_encoders = load_artifacts(model_path, encoder_path)
    print(f"[Inference] 모델·인코더 로딩 완료 ({model_path})")
    return _cached_model, _cached_label_encoders


def ensure_feature_frame(incident: dict, label_encoders: dict) -> pd.DataFrame:
    """입력 인시던트 데이터 → ML 모델 추론용 피처 프레임 (33개 피처)."""

    # [1] 범주형 — 기본값 + LabelEncoder 변환
    for col in CAT_COLS:
        if col not in incident:
            incident[col] = "미상"
        if col in label_encoders:
            try:
                incident[col] = int(label_encoders[col].transform([incident[col]])[0])
            except ValueError:
                # 학습 데이터에 없는 값 → 첫 번째 클래스로 대체
                incident[col] = int(label_encoders[col].transform(
                    label_encoders[col].classes_[0:1]
                )[0])

    # [2] 수치형 — 안전하게 int/float 변환
    def _safe_num(v, default=0):
        if isinstance(v, (int, float)):
            return v
        try:
            return float(v)
        except (TypeError, ValueError):
            return default

    for col in NUM_COLS:
        incident[col] = _safe_num(incident.get(col, 0))

    hour = int(incident.get("FIRE_HOUR", 0))
    month = int(incident.get("FIRE_MONTH", 1))
    floors = int(incident.get("GRND_NOFL", 0))
    area = float(incident.get("BLDG_GFA", 0))
    humidity = float(incident.get("HR_UNIT_HUM", 50))

    # [3] 이진형
    for col in BIN_COLS:
        v = str(incident.get(col, "N")).strip().upper()
        incident[col] = 1 if v == "Y" else 0

    # [4] 파생 피처
    incident["NIGHT_FLAG"] = 1 if (hour >= 21 or hour < 6) else 0
    incident["EARLY_MORNING"] = 1 if (0 <= hour < 6) else 0
    incident["PEAK_HOUR"] = 1 if (10 <= hour < 20) else 0

    if month in [12, 1, 2]:
        incident["SEASON"] = 0
    elif month in [3, 4, 5]:
        incident["SEASON"] = 1
    elif month in [6, 7, 8]:
        incident["SEASON"] = 2
    else:
        incident["SEASON"] = 3

    incident["IS_HIGH_RISE"] = 1 if floors >= 15 else 0
    incident["SUPER_HIGH_RISE"] = 1 if floors >= 30 else 0
    incident["IS_LARGE_BUILDING"] = 1 if area >= 5000 else 0
    incident["IS_SUPER_LARGE"] = 1 if area >= 20000 else 0

    high_risk_structures = {"목조", "샌드위치패널조", "컨테이너조", "연와조"}
    struct_name = incident.get("BLDG_STRCTR_NM", "미상")
    incident["HIGH_RISK_STRUCT"] = 1 if str(struct_name) in high_risk_structures else 0

    incident["LOW_HUMIDITY"] = 1 if humidity < 30 else 0
    incident["VERY_LOW_HUMIDITY"] = 1 if humidity < 20 else 0

    wind_speed = incident.get("HR_UNIT_WSPD_INFO", "미상")
    strong_winds = {"9~12 m/s", "13~17 m/s", "18 m/s 이상"}
    extreme_winds = {"13~17 m/s", "18 m/s 이상"}
    incident["STRONG_WIND"] = 1 if str(wind_speed) in strong_winds else 0
    incident["EXTREME_WIND"] = 1 if str(wind_speed) in extreme_winds else 0

    incident["COMPOSITE_RISK"] = (
        incident["IS_HIGH_RISE"] + incident["STRONG_WIND"] +
        incident["NIGHT_FLAG"] + incident["HIGH_RISK_STRUCT"]
    )

    # [5] 최종 프레임
    feature_df = pd.DataFrame({col: [incident.get(col, 0)] for col in FEATURES})
    
    # 타입 변환
    for col in CAT_COLS:
        if col in feature_df.columns:
            feature_df[col] = feature_df[col].astype("int64")
    
    return feature_df


def escalate(decision_code: str, steps: int) -> str:
    idx = DECISION_ORDER.index(decision_code)
    idx = min(idx + steps, len(DECISION_ORDER) - 1)
    return DECISION_ORDER[idx]


def build_chat_completions_url(base_url: str) -> str:
    if "localhost" in base_url or "127.0.0.1" in base_url:
        # Ollama 직접 연결
        return f"{base_url}/api/chat"
    else:
        # LiteLLM
        return f"{base_url.rstrip('/')}/v1/chat/completions"


def deterministic_sop_decision(incident: dict, risk_prob: float):
    used_rules = []
    if risk_prob >= 0.70:
        decision = "EVACUATE_NOW"
        used_rules.append("R1")
    elif risk_prob >= 0.50:
        decision = "RECHECK_ONSITE"
        used_rules.append("R2")
    else:
        decision = "STANDARD_RESPONSE"
        used_rules.append("R3")

    if str(incident.get("BLDG_STRCTR_NM", "")) in HIGH_COMBUSTIBLE_STRUCTURES:
        decision = escalate(decision, 1)
        used_rules.append("R4")

    if str(incident.get("HR_UNIT_WSPD_INFO", "")) in HIGH_WIND_BUCKETS:
        decision = escalate(decision, 1)
        used_rules.append("R5")

    return decision, sorted(set(used_rules))


def calculate_scoring(incident: dict, risk_prob: float) -> dict:
    """ML 위험도 + 건축/환경 요소로 점수 계산"""
    scores = {
        "ml_base_score": 0,
        "ml_base_reason": "",
        "additional_scores": [],
        "total_score": 0,
    }
    
    # [1] ML 위험도 기반 기초 점수
    if risk_prob >= 0.70:
        scores["ml_base_score"] = 3
        scores["ml_base_reason"] = "R1: ML 위험도 >= 0.70 (고위험)"
    elif risk_prob >= 0.50:
        scores["ml_base_score"] = 2
        scores["ml_base_reason"] = "R2: 0.50 <= ML 위험도 < 0.70 (중위험)"
    else:
        scores["ml_base_score"] = 1
        scores["ml_base_reason"] = "R3: ML 위험도 < 0.50 (저위험)"
    
    # [2] 건축/환경 요소 추가 점수
    additional = scores["ml_base_score"]
    applied_rules = []
    
    # 고연소성 구조
    if str(incident.get("BLDG_STRCTR_NM", "")) in HIGH_COMBUSTIBLE_STRUCTURES:
        additional += 1
        applied_rules.append("R4 (고연소성 구조 +1)")
    
    # 강풍
    if str(incident.get("HR_UNIT_WSPD_INFO", "")) in HIGH_WIND_BUCKETS:
        additional += 1
        applied_rules.append("R5 (강풍 +1)")
    
    # 고층 건물 (15층 이상)
    floors = incident.get("GRND_NOFL", 0)
    if isinstance(floors, str):
        try:
            floors = int(floors)
        except:
            floors = 0
    if floors >= 15:
        additional += 1
        applied_rules.append(f"R6 (고층 {floors}층 +1)")
    
    # 대형 건물 (5000m² 이상)
    area = incident.get("BLDG_GFA", 0)
    if isinstance(area, str):
        try:
            area = int(area)
        except:
            area = 0
    if area >= 5000:
        additional += 1
        applied_rules.append(f"R7 (대형 {area}m² +1)")
    
    # 야간 (21~06시)
    hour = incident.get("FIRE_HOUR", 0)
    if isinstance(hour, str):
        try:
            hour = int(hour)
        except:
            hour = 0
    if hour >= 21 or hour < 6:
        additional += 1
        applied_rules.append(f"R8 (야간 {hour}시 +1)")
    
    scores["additional_scores"] = applied_rules
    scores["total_score"] = min(additional, 5)  # 최대 5단계
    
    return scores


def _build_sop_system_prompt() -> str:
    """SOP PDF 기반 시스템 프롬프트 생성 — 근거 태깅 + Guardrail 포함"""
    return f"""당신은 소방 지휘관을 보조하는 AI입니다.

=== SOP 지휘통제절차 (SOP 101-110) ===
{SOP_CONTEXT}

=== 대응단계 발령 기준 ===
{RESPONSE_STAGE_GUIDE}

## 판정 규칙
1. 위 SOP 문서와 대응단계 기준**만** 근거로 판단하라. 문서에 없는 지식·추측·일반 상식을 사용하지 마라.
2. 모든 판정 이유와 조치사항에 반드시 **근거 SOP 번호**를 [SOP 1XX] 형식으로 태깅하라.
   예: "고층 건물 내부진입 → 공격전략 적용 [SOP 106]"
3. ML 위험확률과 판정 단계가 모순되지 않는지 스스로 검증하라.
   - ML ≥ 0.70인데 1단계 판정 = 모순 → 최소 3단계
   - ML < 0.30인데 4단계 이상 판정 = 모순 → 근거 재확인
4. 조치사항은 SOP 문서에 명시된 절차만 포함하라. 문서에 없는 조치를 생성하지 마라.
5. 이 결과는 **AI 참고용**이며 최종 판단은 현장 지휘관에게 있음을 전제한다.

## 응답 형식 (반드시 아래 JSON만 출력)
```json
{{
  "response_stage": <1-5 정수>,
  "reason": "<[SOP 1XX] 근거를 포함한 판정 이유 (한국어, 80자 이내)>",
  "required_actions": ["<[SOP 1XX] 근거 포함 조치 1>", "<조치 2>", "<조치 3>"],
  "sop_references": ["SOP 101", "SOP 106"],
  "confidence": "<high|medium|low>"
}}
```
JSON 외에 다른 텍스트를 출력하지 마세요."""


def _build_sop_user_message(incident: dict, risk_prob: float) -> str:
    """ML 결과 + 신고 데이터를 LLM 사용자 메시지로 변환"""
    # 주요 필드 한국어 변환
    struct_name = incident.get("BLDG_STRCTR_NM", "미상")
    floors = incident.get("GRND_NOFL", 0)
    area = incident.get("BLDG_GFA", 0)
    wind = incident.get("HR_UNIT_WSPD_INFO", "미상")
    humidity = incident.get("HR_UNIT_HUM", "미상")
    month = incident.get("FIRE_MONTH", "미상")
    hour = incident.get("FIRE_HOUR", "미상")
    dow = incident.get("DOW_NM", "미상")

    return f"""## ML 화재 위험도 분석 결과
- 위험 확률: {risk_prob:.4f} ({risk_prob:.1%})
- 위험 라벨: {"고위험" if risk_prob > 0.5 else "저위험"}

## 신고 데이터
- 건물 구조: {struct_name}
- 지상 층수: {floors}층
- 건물 연면적: {area}m²
- 풍속: {wind}
- 습도: {humidity}%
- 발화 시각: {month}월 {dow}요일 {hour}시
- 야간 여부: {"야간" if incident.get("NIGHT_FLAG", 0) else "주간"}
- 고층 여부: {"고층(15층+)" if incident.get("IS_HIGH_RISE", 0) else "일반"}
- 강풍 여부: {"강풍" if incident.get("STRONG_WIND", 0) else "정상"}
- 고위험 구조: {"해당" if incident.get("HIGH_RISK_STRUCT", 0) else "해당없음"}

위 정보를 바탕으로 SOP 대응단계(1-5)를 판정하세요."""


def _call_ollama_for_sop(system_prompt: str, user_message: str) -> dict:
    """Ollama API를 호출하여 SOP 대응단계를 판정."""
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "qwen3:8b")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "stream": False,
        "think": False,
        "options": {"temperature": 0.2, "num_predict": 8192, "num_ctx": 8192},
    }

    try:
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            f"{base_url}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read())
            content = result.get("message", {}).get("content", "")
            print(f"[SOP-LLM] Ollama 원문 응답: {content[:500]}")
            parsed = _parse_llm_json(content)
            if parsed is None:
                print(f"[SOP-LLM] JSON 파싱 실패 — 원문: {content[:300]}")
            return parsed
    except Exception as e:
        print(f"[SOP-LLM] Ollama 호출 실패: {type(e).__name__}: {e}")
        return None


def _parse_llm_json(text: str) -> dict:
    """LLM 응답에서 JSON을 추출."""
    # thinking 모델의 <thought>...</thought> 블록 제거 (exaone-deep 등)
    text = re.sub(r"<thought>.*?</thought>", "", text, flags=re.DOTALL).strip()
    # ```json ... ``` 블록 추출
    m = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if m:
        text = m.group(1)
    else:
        # { ... } 블록 추출
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            text = m.group(0)

    try:
        obj = json.loads(text)
        if "response_stage" in obj:
            return obj
    except (json.JSONDecodeError, TypeError):
        pass
    return None


def call_ollama_sop(
    incident: dict,
    risk_prob: float,
) -> dict:
    """LLM 기반 SOP 대응단계 판정 (SOP 101-110 문서 기반)

    Ollama LLM에 SOP 문서 컨텍스트 + ML 결과를 전달하여 판정.
    LLM 실패 시 폴백 없이 에러를 그대로 반환한다.
    """
    system_prompt = _build_sop_system_prompt()
    user_message = _build_sop_user_message(incident, risk_prob)
    llm_result = _call_ollama_for_sop(system_prompt, user_message)

    if llm_result and isinstance(llm_result.get("response_stage"), (int, float)):
        stage = int(llm_result["response_stage"])
        stage = max(1, min(5, stage))

        # --- 정합성 검사 (Guardrail #3): ML 위험도 vs LLM 판정 모순 보정 ---
        corrected = False
        if risk_prob >= 0.70 and stage < 3:
            print(f"[SOP-LLM] 정합성 보정: ML={risk_prob:.2%} 고위험인데 {stage}단계 → 3단계로 상향")
            stage = 3
            corrected = True
        elif risk_prob < 0.30 and stage >= 4:
            print(f"[SOP-LLM] 정합성 보정: ML={risk_prob:.2%} 저위험인데 {stage}단계 → 3단계로 하향")
            stage = 3
            corrected = True

        stage_meta = get_stage_metadata(stage)

        sop_refs = llm_result.get("sop_references", [])
        if not isinstance(sop_refs, list):
            sop_refs = []
        confidence = llm_result.get("confidence", "medium")
        reason = str(llm_result.get("reason", ""))[:100]
        if corrected:
            reason = f"[정합성 보정] {reason}"
        actions = llm_result.get("required_actions", [])
        if not isinstance(actions, list):
            actions = []
        actions = [str(a).strip()[:100] for a in actions if str(a).strip()][:5]

        parsed = {
            "response_stage": stage,
            "stage_kr": stage_meta["kr"],
            "applied_rules": [],
            "reason": reason or f"LLM 판정: {stage}단계 ({stage_meta['kr']})",
            "required_actions": actions or [
                stage_meta["resources"].split("+")[0],
                stage_meta["command_level"],
                "상황 보고 갱신",
            ],
            "source": "llm_sop",
            "sop_references": sop_refs,
            "confidence": confidence,
            "guardrail_corrected": corrected,
        }
        print(f"[SOP-LLM] LLM 판정 성공: {stage}단계 ({stage_meta['kr']}) confidence={confidence}")
        return sanitize_stage_output(parsed, risk_prob, incident)

    # LLM 실패 — 에러 정보를 그대로 반환
    error_msg = "[SOP-LLM] LLM 판정 실패"
    if llm_result is None:
        error_msg += " — Ollama 응답 없음 또는 JSON 파싱 실패"
    else:
        error_msg += f" — response_stage 누락 또는 잘못된 타입: {llm_result}"
    print(error_msg)

    return {
        "error": True,
        "error_message": error_msg,
        "source": "llm_failed",
        "llm_raw": llm_result,
        "response_stage": 0,
        "stage_kr": "판정 실패",
        "reason": error_msg,
        "required_actions": [],
        "resources": "",
        "command_level": "",
        "sop_reference": [],
    }


def sanitize_stage_output(obj: dict, risk_prob: float, incident: dict) -> dict:
    """대응단계 응답 검증"""
    response_stage = obj.get("response_stage", 1)
    if not isinstance(response_stage, int):
        try:
            response_stage = int(response_stage)
        except (ValueError, TypeError):
            response_stage = 1
    
    response_stage = max(1, min(5, response_stage))
    stage_meta = get_stage_metadata(response_stage)
    
    stage_kr = obj.get("stage_kr", stage_meta["kr"])
    
    reason = str(obj.get("reason", ""))[:100]
    if not reason:
        reason = f"ML 위험도 {risk_prob:.2%} 기반 {response_stage}단계 판정"
    
    applied_rules = obj.get("applied_rules", [])
    if not isinstance(applied_rules, list):
        applied_rules = []
    applied_rules = [r for r in applied_rules if r in SOP_EXTENDED_RULES]
    
    actions = obj.get("required_actions", [])
    if not isinstance(actions, list):
        actions = []
    actions = [str(x).strip()[:100] for x in actions if str(x).strip()][:5]
    if not actions:
        actions = [
            stage_meta["resources"].split("+")[0],  # 주요 자원
            stage_meta["command_level"],  # 지휘 수준
            "상황 보고 갱신",
        ]
    
    result = {
        "response_stage": response_stage,
        "stage_kr": stage_kr,
        "sop_reference": stage_meta["sop_range"],
        "applied_rules": applied_rules,
        "reason": reason,
        "required_actions": actions,
        "resources": stage_meta["resources"],
        "command_level": stage_meta["command_level"],
        "source": obj.get("source", "score_based"),
        "disclaimer": "AI 참고용 — 최종 판단은 현장 지휘관에게 있습니다",
    }
    # LLM이 참조한 SOP 번호가 있으면 추가
    if obj.get("sop_references"):
        result["sop_references"] = obj["sop_references"]
    if obj.get("confidence"):
        result["confidence"] = obj["confidence"]
    if obj.get("guardrail_corrected"):
        result["guardrail_corrected"] = obj["guardrail_corrected"]
    return result


def _compute_4axis_risk(incident: dict, risk_prob: float) -> dict:
    """PDF 33p 기반 4축 리스크 스코어링 (0-100 각 축)"""
    # 인명위험축: 야간 + 고층 + 초고층 + 피크시간
    life_risk = 0
    if incident.get("NIGHT_FLAG", 0):
        life_risk += 30
    if incident.get("IS_HIGH_RISE", 0):
        life_risk += 25
    if incident.get("SUPER_HIGH_RISE", 0):
        life_risk += 20
    if incident.get("PEAK_HOUR", 0):
        life_risk += 15
    life_risk += risk_prob * 10  # ML 위험도 반영

    # 연소확대축: 고위험구조 + 강풍 + 극한풍 + 저습도 + 초저습도
    spread_risk = 0
    if incident.get("HIGH_RISK_STRUCT", 0):
        spread_risk += 30
    if incident.get("STRONG_WIND", 0):
        spread_risk += 25
    if incident.get("EXTREME_WIND", 0):
        spread_risk += 15
    if incident.get("LOW_HUMIDITY", 0):
        spread_risk += 15
    if incident.get("VERY_LOW_HUMIDITY", 0):
        spread_risk += 10
    spread_risk += risk_prob * 5

    # 붕괴·구조축: 고층 + 초고층 + 대형 + 초대형
    collapse_risk = 0
    if incident.get("IS_HIGH_RISE", 0):
        collapse_risk += 25
    if incident.get("SUPER_HIGH_RISE", 0):
        collapse_risk += 25
    if incident.get("IS_LARGE_BUILDING", 0):
        collapse_risk += 20
    if incident.get("IS_SUPER_LARGE", 0):
        collapse_risk += 15
    collapse_risk += risk_prob * 15

    # 2차사고축: 강풍 + 야간 + 고위험구조 + 복합위험
    secondary_risk = 0
    if incident.get("STRONG_WIND", 0):
        secondary_risk += 20
    if incident.get("EXTREME_WIND", 0):
        secondary_risk += 15
    if incident.get("NIGHT_FLAG", 0):
        secondary_risk += 20
    if incident.get("HIGH_RISK_STRUCT", 0):
        secondary_risk += 15
    composite = incident.get("COMPOSITE_RISK", 0)
    secondary_risk += min(composite * 10, 30)

    def _level(v):
        if v >= 60: return "위험"
        if v >= 30: return "주의"
        return "양호"

    lr = min(round(life_risk), 100)
    sr = min(round(spread_risk), 100)
    cr = min(round(collapse_risk), 100)
    sc = min(round(secondary_risk), 100)

    return {
        "life_risk":      {"score": lr, "label": "인명위험", "level": _level(lr)},
        "spread_risk":    {"score": sr, "label": "연소확대", "level": _level(sr)},
        "collapse_risk":  {"score": cr, "label": "붕괴/구조", "level": _level(cr)},
        "secondary_risk": {"score": sc, "label": "2차사고",  "level": _level(sc)},
    }


def _compute_top_drivers(model, feature_df, incident: dict) -> list[dict]:
    """XGBoost feature importance × 실제 값 → Top Driver 분석"""
    try:
        importances = model.feature_importances_
        feature_names = list(feature_df.columns)
        values = feature_df.iloc[0].to_dict()

        # 한국어 라벨
        kr_labels = {
            "BLDG_STRCTR_NM": "건물구조", "GRND_NOFL": "지상층수",
            "UDGD_NOFL": "지하층수", "BLDG_GFA": "연면적(m²)",
            "BTTM_AREA": "바닥면적(m²)", "HR_UNIT_WSPD_INFO": "풍속",
            "HR_UNIT_HUM": "습도(%)", "HR_UNIT_ARTMP": "기온(°C)",
            "FIRE_MONTH": "발화월", "FIRE_HOUR": "발화시간", "DOW_NM": "요일",
            "FIRE_TYPE_NM": "화재유형", "FCLT_PLC_LCLSF_NM": "시설장소(대)",
            "FCLT_PLC_MCLSF_NM": "시설장소(중)", "IGTN_HTSRC_NM": "발화열원",
            "IGTN_DMNT_LCLSF_NM": "발화물질", "MUB_YN": "다중이용업소",
            "FIRE_INSRNC_OBLG_TRGT_YN": "화재보험의무", "ARSON_MNG_TRGT_YN": "방화관리",
            "NIGHT_FLAG": "야간", "EARLY_MORNING": "새벽",
            "PEAK_HOUR": "피크시간", "SEASON": "계절",
            "IS_HIGH_RISE": "고층", "SUPER_HIGH_RISE": "초고층",
            "IS_LARGE_BUILDING": "대형건물", "IS_SUPER_LARGE": "초대형건물",
            "HIGH_RISK_STRUCT": "고위험구조", "LOW_HUMIDITY": "저습도",
            "VERY_LOW_HUMIDITY": "초저습도", "STRONG_WIND": "강풍",
            "EXTREME_WIND": "극한풍", "COMPOSITE_RISK": "복합위험도",
        }

        drivers = []
        for i, name in enumerate(feature_names):
            if i < len(importances):
                drivers.append({
                    "feature": name,
                    "feature_kr": kr_labels.get(name, name),
                    "importance": round(float(importances[i]), 4),
                    "value": values.get(name, 0),
                })
        drivers.sort(key=lambda x: x["importance"], reverse=True)
        return drivers[:5]  # Top 5
    except Exception as e:
        print(f"[Top Driver] 분석 실패: {e}")
        return []


def _detect_ood(incident: dict) -> dict:
    """OOD(Out-of-Distribution) 탐지 — 학습 데이터 분포 기준 이상치 검출"""
    warnings = []
    is_ood = False

    # 학습 데이터 기준 정상 범위 (대략적)
    floors = incident.get("GRND_NOFL", 0)
    if isinstance(floors, str):
        floors = int(floors) if floors.isdigit() else 0
    if floors > 50:
        warnings.append(f"지상 {floors}층 — 학습 데이터 범위 초과 (50층+)")
        is_ood = True

    area = incident.get("BLDG_GFA", 0)
    if isinstance(area, str):
        area = int(area) if area.isdigit() else 0
    if area > 50000:
        warnings.append(f"연면적 {area}m² — 학습 데이터 범위 초과 (50,000m²+)")
        is_ood = True

    humidity = incident.get("HR_UNIT_HUM", 50)
    if isinstance(humidity, str):
        humidity = int(humidity) if humidity.isdigit() else 50
    if humidity < 10:
        warnings.append(f"습도 {humidity}% — 극단적 저습도 (학습 데이터 희소 구간)")
        is_ood = True

    struct = str(incident.get("BLDG_STRCTR_NM", ""))
    known_structs = {"철근콘크리트조", "철골조", "목조", "샌드위치패널조", "컨테이너조", "연와조", "조적조"}
    if struct and struct not in known_structs and struct != "unknown":
        warnings.append(f"건물구조 '{struct}' — 학습 데이터에 없는 유형")
        is_ood = True

    confidence = "low" if is_ood else "high"
    return {
        "is_ood": is_ood,
        "confidence": confidence,
        "warnings": warnings,
    }


def run_inference(incident: dict) -> dict:
    """신고 → ML (위험도 + 4축 + Top Driver + OOD) → LLM (SOP 판정)"""
    # 원본 보존 — ensure_feature_frame이 in-place로 label encoding하므로
    original_incident = {k: v for k, v in incident.items()}

    model, label_encoders = _get_artifacts()

    feature_df = ensure_feature_frame(incident, label_encoders)
    risk_prob = float(model.predict_proba(feature_df)[0][1])

    # OOD는 원본(인코딩 전) 값으로 판단해야 정확
    ood_result = _detect_ood(original_incident)

    # [1] ML 위험도 + 4축 리스크 + Top Driver + OOD
    ml_result = {
        "risk_probability": round(risk_prob, 4),
        "risk_label": int(risk_prob > 0.5),
        "four_axis": _compute_4axis_risk(incident, risk_prob),
        "top_drivers": _compute_top_drivers(model, feature_df, incident),
        "ood": ood_result,
    }

    # 원본 값 복원 — API 응답에서 문자열로 표시되도록
    for k, v in original_incident.items():
        incident[k] = v

    # [2] LLM이 SOP 101-110 문서 기반으로 대응단계 판정
    sop_result = call_ollama_sop(incident, risk_prob)

    return {
        "ml": ml_result,
        "sop": sop_result,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--incident",
        type=str,
        default='{"BLDG_STRCTR_NM":"철근콘크리트조","GRND_NOFL":5,"BLDG_GFA":2500,"HR_UNIT_WSPD_INFO":"3~5 m/s","HR_UNIT_HUM":45,"FIRE_MONTH":3,"FIRE_HOUR":14,"DOW_NM":"목"}',
    )
    args = parser.parse_args()
    incident = json.loads(args.incident)
    result = run_inference(incident)
    print(json.dumps(result, indent=2, ensure_ascii=False))
