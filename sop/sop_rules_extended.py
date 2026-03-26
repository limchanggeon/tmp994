# 소방 표준작전절차(SOP 101-504) 확장 규칙
# 대응단계 발령 기준 (제15조의2 기반)

# ============================================================================
# 대응단계 정의 (1-5단계)
# ============================================================================
RESPONSE_STAGES = {
    1: {
        "name": "1단계: 초기대응",
        "kr": "초기대응",
        "trigger": "선착대 자체대응 가능",
        "resources": "선착대만 (소방차 2-3대)",
        "command_level": "선착대장",
        "sop_range": ["SOP 101-103"],  # 기본 지휘체계
    },
    2: {
        "name": "2단계: 기본출동",
        "kr": "기본출동",
        "trigger": "추가자원 필요, 기본 소극대응",
        "resources": "소방대 1개 중대 규모",
        "command_level": "소방서장급",
        "sop_range": ["SOP 104-105", "SOP 103"],  # 지휘소 설치, 자원대기소
    },
    3: {
        "name": "3단계: 능동대응",
        "kr": "능동대응",
        "trigger": "복수기관 연계, 특수대 투입",
        "resources": "소방대 2개 중대 이상 + 특수대",
        "command_level": "소방본부장급",
        "sop_range": ["SOP 105-106", "SOP 200-299"],  # 조직 확장, 전략수립
    },
    4: {
        "name": "4단계: 광역지원",
        "kr": "광역지원",
        "trigger": "광역 재난, 다중기관 통합",
        "resources": "광역 긴급구조기관 총동원",
        "command_level": "시도통제단장",
        "sop_range": ["SOP 101-110", "SOP 500"],  # 통제단 운영, 상황관리
    },
    5: {
        "name": "5단계: 재난위기",
        "kr": "재난위기",
        "trigger": "대형 복합재난, 위기상황",
        "resources": "중앙 긴급구조 개입",
        "command_level": "중앙통제단장",
        "sop_range": ["SOP 101-115", "SOP 105-106"],  # 전면 재구성
    },
}

# ============================================================================
# 확장 SOP 규칙 (R1-R30+)
# ============================================================================
SOP_EXTENDED_RULES = {
    # ========== 기존 R1-R5 (위험도 기반) ==========
    "R1": {
        "description": "ML 고위험 확률 >= 0.70 → 즉시 대피",
        "category": "ML_RISK",
        "stage_impact": 3,  # 1단계 상향값
        "priority": "CRITICAL",
        "sop_ref": "SOP 101 (지휘권 선언)",
    },
    "R2": {
        "description": "ML 0.50 <= 확률 < 0.70 → 현장 재평가",
        "category": "ML_RISK",
        "stage_impact": 1,
        "priority": "HIGH",
        "sop_ref": "SOP 102 (상황 판단)",
    },
    "R3": {
        "description": "ML 확률 < 0.50 → 표준 대응",
        "category": "ML_RISK",
        "stage_impact": 0,
        "priority": "MEDIUM",
        "sop_ref": "SOP 103 (기본 자원 관리)",
    },
    "R4": {
        "description": "가연성 높은 구조(목조/샌드위치/컨테이너) → 1단계 상향",
        "category": "STRUCTURE",
        "stage_impact": 1,
        "priority": "HIGH",
        "sop_ref": "SOP 200 (화재유형)",
    },
    "R5": {
        "description": "강풍(9~12 m/s 이상) → 1단계 상향",
        "category": "ENVIRONMENT",
        "stage_impact": 1,
        "priority": "HIGH",
        "sop_ref": "SOP 200 (환경요인)",
    },

    # ========== 지휘체계 규칙 (R6-R10 from SOP 101-103) ==========
    "R6": {
        "description": "다중 기관 출동 필요 → 통제단 설치",
        "category": "COMMAND",
        "stage_impact": 2,  # 2단계 이상
        "trigger": "기관 2개 이상 또는 인원 50명 이상",
        "sop_ref": "SOP 104 (현장지휘소 설치)",
    },
    "R7": {
        "description": "사상자 20명 이상 → 보건당국 연계",
        "category": "CASUALTY",
        "stage_impact": 1,
        "trigger": "손상자 >= 20",
        "sop_ref": "SOP 20 (응급의료소 설치)",
    },
    "R8": {
        "description": "건물 고층(초고층 구조) → 고도 전술 필요",
        "category": "STRUCTURE",
        "stage_impact": 2,
        "trigger": "GRND_NOFL >= 30층",
        "sop_ref": "SOP 103 (고층건물 특례)",
    },
    "R9": {
        "description": "구조대상자 발생 → 즉시 구조 조직 투입",
        "category": "RESCUE",
        "stage_impact": 2,
        "trigger": "갇힌 인원 있음",
        "sop_ref": "SOP 105 (구조 조직 확장)",
    },
    "R10": {
        "description": "유해화학물질 누출 우려 → 특수 대응",
        "category": "HAZMAT",
        "stage_impact": 3,
        "trigger": "화학물질 취급 시설",
        "sop_ref": "SOP 300 (사고유형 - 유해화학)",
    },

    # ========== 자원관리 규칙 (R11-R15 from SOP 103-104) ==========
    "R11": {
        "description": "자원대기소 2개 이상 설치 필요",
        "category": "RESOURCE",
        "stage_impact": 1,
        "trigger": "현장 면적 > 100,000m²",
        "sop_ref": "SOP 103 (자원대기소)",
    },
    "R12": {
        "description": "자원집결지 설치 임계점",
        "category": "RESOURCE",
        "stage_impact": 2,
        "trigger": "인원 필요 > 500명",
        "sop_ref": "SOP 18-19 (자원집결지)",
    },
    "R13": {
        "description": "광역 자원 지원 요청",
        "category": "RESOURCE",
        "stage_impact": 2,
        "trigger": "구(시/군) 자원 부족",
        "sop_ref": "SOP 11-12 (상급 지원)",
    },
    "R14": {
        "description": "특수장비 필요 (무인기, 건설기계 등)",
        "category": "RESOURCE",
        "stage_impact": 1,
        "trigger": "고층 구조 또는 붕괴 위험",
        "sop_ref": "SOP 300 (구조 전문장비)",
    },
    "R15": {
        "description": "의료자원 부족 → 상급 의료기관 지원",
        "category": "MEDICAL",
        "stage_impact": 1,
        "trigger": "손상자 > 100명",
        "sop_ref": "SOP 20-21 (응급의료)",
    },

    # ========== 안전관리 규칙 (R16-R20 from SOP 108) ==========
    "R16": {
        "description": "대원 안전 최우선 → 진입 금지 판단",
        "category": "SAFETY",
        "stage_impact": -2,  # 단계 하향 또는 보류
        "trigger": "구조대상자 없고 위험 극대",
        "sop_ref": "SOP 108 (안전관리)",
    },
    "R17": {
        "description": "2중 통제선 설치 필요",
        "category": "SAFETY",
        "stage_impact": 0,
        "trigger": "민간인 피해 우려",
        "sop_ref": "SOP 17 (통제선)",
    },
    "R18": {
        "description": "현장안전담당관 배치 필수",
        "category": "SAFETY",
        "stage_impact": 0,
        "trigger": "모든 2단계 이상 현장",
        "sop_ref": "SOP 108 (안전담당)",
    },
    "R19": {
        "description": "헬기 출동 필요",
        "category": "AIROPS",
        "stage_impact": 1,
        "trigger": "지상 접근 불가 또는 고층 구조",
        "sop_ref": "SOP 104 (비상헬기장)",
    },
    "R20": {
        "description": "언론 공동취재단 구성",
        "category": "MEDIA",
        "stage_impact": 0,
        "trigger": "1단계 이상 & 공개 가능",
        "sop_ref": "SOP 26 (공동취재단)",
    },

    # ========== 고급 전술 규칙 (R21-R30) ==========
    "R21": {
        "description": "공격전략(Offensive) 선언",
        "category": "STRATEGY",
        "stage_impact": 2,
        "trigger": "인명 구조 가능성 높음",
        "sop_ref": "SOP 106 (전략 수립)",
    },
    "R22": {
        "description": "방어전략(Defensive) 선언",
        "category": "STRATEGY",
        "stage_impact": 1,
        "trigger": "확산 방지 필요",
        "sop_ref": "SOP 106 (전략 수립)",
    },
    "R23": {
        "description": "병행전략(Combination) 선언",
        "category": "STRATEGY",
        "stage_impact": 2,
        "trigger": "구조 + 확산방지 동시",
        "sop_ref": "SOP 106 (전략 수립)",
    },
    "R24": {
        "description": "디브리핑 필수 (사망자 또는 특수상황)",
        "category": "DEBRIEF",
        "stage_impact": 0,
        "trigger": "사망 또는 대형사고",
        "sop_ref": "SOP 113 (디브리핑)",
    },
    "R25": {
        "description": "무선통신 우선순위 상향 (대원 안전)",
        "category": "COMMS",
        "stage_impact": 0,
        "trigger": "생명 위협 상황",
        "sop_ref": "SOP 107 (무선통신)",
    },
}

# ============================================================================
# 대응단계 발령 로직
# ============================================================================
def calculate_response_stage(
    ml_risk_prob: float,
    incident: dict,
    applied_rules: list,
) -> int:
    """
    ML 위험도 + SOP 규칙 → 대응단계 산출
    """
    base_stage = 1
    
    # ML 위험도 기반 초기값
    if ml_risk_prob >= 0.70:
        base_stage = 3  # R1: 즉시 대피 = 3단계
    elif ml_risk_prob >= 0.50:
        base_stage = 2  # R2: 재평가 = 2단계
    else:
        base_stage = 1  # R3: 표준 = 1단계
    
    current_stage = base_stage
    
    # 규칙별 단계 조정
    for rule_code in applied_rules:
        if rule_code in SOP_EXTENDED_RULES:
            impact = SOP_EXTENDED_RULES[rule_code].get("stage_impact", 0)
            current_stage += impact
    
    # 경계값: 1~5
    current_stage = max(1, min(5, current_stage))
    
    return int(current_stage)


def get_stage_metadata(stage: int) -> dict:
    """대응단계별 메타데이터 반환"""
    return RESPONSE_STAGES.get(stage, RESPONSE_STAGES[1])


if __name__ == "__main__":
    import json
    # 테스트
    print("=== 대응단계 정의 ===")
    for stage, info in RESPONSE_STAGES.items():
        print(f"{stage}: {info['kr']}")
    
    print("\n=== 확장 규칙 샘플 (R1-R10) ===")
    for i in range(1, 11):
        code = f"R{i}"
        if code in SOP_EXTENDED_RULES:
            rule = SOP_EXTENDED_RULES[code]
            print(
                f"{code}: {rule['description']} (영향도: {rule['stage_impact']:+d})"
            )
