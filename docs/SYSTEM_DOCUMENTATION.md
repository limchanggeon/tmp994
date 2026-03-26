# AI 기반 소방지휘보좌 시스템 — 기술 문서

> Hybrid AI (ML + LLM + Rule/Fallback) 기반 화재 현장 지휘관 의사결정 보조 시스템
> 최종 산출물: **CAN Card** (Conditions / Actions / Needs) + 대응단계(1~5)

---

## 목차

1. [시스템 개요](#1-시스템-개요)
2. [3-서버 아키텍처](#2-3-서버-아키텍처)
3. [전체 데이터 파이프라인](#3-전체-데이터-파이프라인)
4. [Stage A — 자연어 파싱](#4-stage-a--자연어-파싱)
5. [주소 추출 → 지오코딩 → 기상 조회](#5-주소-추출--지오코딩--기상-조회)
6. [Stage B — ML 추론 (XGBoost)](#6-stage-b--ml-추론-xgboost)
7. [Stage C — SOP LLM 판정](#7-stage-c--sop-llm-판정)
8. [CAN Card 조립](#8-can-card-조립)
9. [건물 위험도 분석 파이프라인](#9-건물-위험도-분석-파이프라인)
10. [외부 API 연동](#10-외부-api-연동)
11. [프론트엔드 (React)](#11-프론트엔드-react)
12. [데이터베이스 (SQLite)](#12-데이터베이스-sqlite)
13. [환경변수](#13-환경변수)
14. [프로젝트 디렉토리 구조](#14-프로젝트-디렉토리-구조)
15. [실행 및 테스트](#15-실행-및-테스트)
16. [운영 주의사항](#16-운영-주의사항)

---

## 1. 시스템 개요

### 1.1 목적

119 신고 자연어를 구조화 데이터로 변환하고, ML 위험도와 SOP 문서 기반 LLM 판단을 결합하여 **지휘관의 초기 의사결정을 보조**한다.

### 1.2 핵심 산출물

| 산출물 | 설명 |
|--------|------|
| 화재 위험도 확률 | XGBoost → 0~1 확률값 |
| 4축 위험도 | 인명/연소확대/붕괴/2차사고 (각 0~100) |
| SOP 대응단계 | 1~5단계 (Ollama LLM 판정, SOP 101-110 근거) |
| CAN Card | Conditions(상황) / Actions(조치) / Needs(소요) |
| 건물 위험도 | V-WORLD 건물 GIS + 소화전 + 규칙 점수(0~100) |

---

## 2. 3-서버 아키텍처

```
┌────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│  React 프론트   │────▶│  Node.js Express  │────▶│  FastAPI (Python)    │
│  (Vite :5173)  │◀────│  (Bridge :3000)   │◀────│  (AI Engine :8000)  │
└────────────────┘     └──────────────────┘     └─────────────────────┘
                              │                         │
                              │                         ├── Ollama LLM (qwen3:8b)
                              │                         ├── XGBoost 모델
                              ▼                         ├── V-WORLD API
                        SQLite DB                       ├── 기상청 API
                        (인시던트 저장)                   └── 소방용수 CSV
```

### 2.1 각 서버 역할

| 서버 | 포트 | 역할 | 진입점 |
|------|------|------|--------|
| **React (Vite)** | 5173 | 사용자 UI, 대시보드 시각화 | `ai_fire_command_and_control/` |
| **Node.js Express** | 3000 | API 브리지, SQLite 영속성, 폴백 처리 | `ai_fire_command_and_control/server/src/index.js` |
| **FastAPI** | 8000 | NL 파싱 → ML 추론 → SOP 판정 → 지오코딩/기상 | `app.py` |

### 2.2 통신 흐름

```
React (fetch)
  ↓ POST /api/incidents        ← Vite 프록시 → localhost:3000
Node.js Express
  ↓ POST /api/analyze           ← HTTP fetch → localhost:8000
FastAPI
  ↓ Ollama /api/chat            ← HTTP → localhost:11434
  ↓ V-WORLD API                 ← HTTPS → api.vworld.kr
  ↓ 기상청 API                   ← HTTPS → apihub.kma.go.kr
```

Vite 개발 서버 프록시 설정 (`vite.config.js`):
```js
server: {
  proxy: {
    '/api': { target: 'http://localhost:3000', changeOrigin: true }
  }
}
```

### 2.3 API 엔드포인트 목록

#### FastAPI (Python, :8000)

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/health` | 헬스 체크 |
| POST | `/api/analyze` | **핵심** — 자연어 → 파싱 → ML → SOP → CAN Card |
| POST | `/api/building-risk` | 좌표 → 건물 위험도 분석 |
| GET | `/api/sop-context` | SOP 101-110 문서 + 대응단계 기준 반환 |

#### Node.js Express (:3000)

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/api/health` | 헬스 체크 |
| POST | `/api/incidents` | 신고 입력 → FastAPI 호출 → DB 저장 → 전체 응답 |
| GET | `/api/incidents/:id` | 인시던트 조회 (incident + entities + can_card) |
| GET | `/api/incidents/:id/timeline` | 분석 로그 타임라인 |
| POST | `/api/building-risk` | FastAPI 프록시 (패스스루) |
| GET | `/api/sop-context` | FastAPI 프록시 (패스스루) |

---

## 3. 전체 데이터 파이프라인

### 3.1 메인 플로우차트

```
사용자 입력: "대전시청 5층 화재발생, 연기 많고 바람 강함"
  │
  ▼
┌──────────────────────────────────────────────────────────────┐
│  [React] IncidentInputPage → analyzeIncident(userInput)     │
│    → POST /api/incidents { transcript: "..." }              │
└──────────────────────────────┬───────────────────────────────┘
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  [Node.js] pipeline.js → analyzeIncident()                  │
│    1. INSERT incidents (status=RECEIVED)                     │
│    2. callMlService({ transcript, address })                │
│       → POST /api/analyze { user_input: "..." }            │
│    3. INSERT can_cards (DB 저장)                             │
│    4. UPDATE incidents (status=COMPLETED)                    │
│    5. 응답: { incidentId, canCard, ...mlPayload }           │
└──────────────────────────────┬───────────────────────────────┘
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  [FastAPI] app.py → POST /api/analyze                       │
│                                                              │
│  ┌─[Stage A] 자연어 파싱 ─────────────────────────────────┐  │
│  │  parse_incident_report(user_input)                     │  │
│  │  1차: Ollama LLM (qwen3:8b, temp=0.1)                 │  │
│  │  2차: 규칙 기반 폴백 (키워드 + 정규식)                  │  │
│  │  → incident_data (33개 피처용 중간 데이터)             │  │
│  │  → extracted_address ("대전시청")                       │  │
│  └────────────────────────────────────────────────────────┘  │
│                          ▼                                   │
│  ┌─[주소→좌표→기상] ──────────────────────────────────────┐  │
│  │  geocode_address("대전시청")                           │  │
│  │  → V-WORLD: 도로명→지번→장소검색→단순화 재시도        │  │
│  │  → { lat: 36.35, lng: 127.38,                         │  │
│  │      full_address: "대전광역시 서구 둔산로 100" }      │  │
│  │                                                        │  │
│  │  get_current_weather(36.35, 127.38)                    │  │
│  │  → 기상청 초단기예보 API (LCC 격자 변환)               │  │
│  │  → { temperature: 19, humidity: 20, wind_speed: 1.0 }  │  │
│  │                                                        │  │
│  │  기상 데이터 → incident_data에 주입                     │  │
│  │  (HR_UNIT_ARTMP, HR_UNIT_HUM, HR_UNIT_WSPD_INFO)      │  │
│  └────────────────────────────────────────────────────────┘  │
│                          ▼                                   │
│  ┌─[Stage B] ML 추론 (XGBoost) ──────────────────────────┐  │
│  │  ensure_feature_frame() → 33개 피처 프레임 구성         │  │
│  │  model.predict_proba() → risk_probability (0~1)        │  │
│  │  _compute_4axis_risk() → 4축 위험도                    │  │
│  │  _compute_top_drivers() → 상위 5개 영향 피처           │  │
│  │  _detect_ood() → Out-of-Distribution 탐지              │  │
│  └────────────────────────────────────────────────────────┘  │
│                          ▼                                   │
│  ┌─[Stage C] SOP LLM 판정 ───────────────────────────────┐  │
│  │  call_ollama_sop(incident, risk_prob)                  │  │
│  │  SOP 101-110 컨텍스트 + ML 결과 → Ollama LLM          │  │
│  │  → response_stage (1-5), reason, required_actions      │  │
│  │  → Guardrail 정합성 보정                               │  │
│  └────────────────────────────────────────────────────────┘  │
│                          ▼                                   │
│  ┌─[응답 조립] ───────────────────────────────────────────┐  │
│  │  _build_can_card() → CAN Card 구조 생성                │  │
│  │  _label_incident() → 한국어 라벨 매핑                  │  │
│  │                                                        │  │
│  │  → { parsing, location, weather, ml, sop, can_card }   │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  [React] AnalysisContext → state 업데이트                    │
│    data = 전체 응답                                          │
│    buildingData = fetchBuildingRisk(lat, lng) (자동 후속 호출)│
│    → 대시보드, 엔티티, CAN Card, 지도 등 컴포넌트 렌더링     │
└──────────────────────────────────────────────────────────────┘
```

### 3.2 건물 위험도 후속 호출

```
분석 완료 + 좌표 존재 시 (AnalysisContext에서 자동 실행):
  │
  ▼
React → POST /api/building-risk { lat, lng }
  → Node.js (프록시) → FastAPI
    → V-WORLD WFS 건물 검색 (bbox ±0.005°)
    → 소방용수 CSV 검색 (haversine 500m)
    → 규칙 기반 위험점수(0~100)
  → { building, risk_score, risk_level, nearest_hydrant, commander_notes }
```

### 3.3 최종 응답 JSON 구조

```json
{
  "status": "success",
  "elapsed_ms": 2345,

  "parsing": {
    "source": "local_llm|rule_based",
    "confidence": 0.85,
    "incident_data": {
      "BLDG_STRCTR_NM": "철근콘크리트조",
      "GRND_NOFL": 5,
      "BLDG_GFA": 1000,
      "HR_UNIT_ARTMP": 19.0,
      "HR_UNIT_HUM": 20,
      "HR_UNIT_WSPD_INFO": "1~3 m/s",
      "FIRE_MONTH": 3,
      "FIRE_HOUR": 14,
      "..."
    },
    "incident_labels": {
      "BLDG_STRCTR_NM": { "label": "건물 구조", "value": "철근콘크리트조", "unit": "" },
      "GRND_NOFL": { "label": "지상 층수", "value": 5, "unit": "층" },
      "..."
    },
    "notes": [],
    "warnings": []
  },

  "location": {
    "extracted_address": "대전시청",
    "geocoded": true,
    "lat": 36.3505,
    "lng": 127.3847,
    "full_address": "대전광역시 서구 둔산로 100"
  },

  "weather": {
    "rain_type": 0,
    "rainfall": 0.0,
    "sky": 1,
    "temperature": 19.0,
    "humidity": 20,
    "wind_direction": 352,
    "wind_speed": 1.0
  },

  "ml": {
    "risk_probability": 0.6532,
    "risk_label": 1,
    "four_axis": {
      "life_risk":      { "score": 22, "label": "인명위험", "level": "양호" },
      "spread_risk":    { "score": 8,  "label": "연소확대", "level": "양호" },
      "collapse_risk":  { "score": 12, "label": "붕괴/구조", "level": "양호" },
      "secondary_risk": { "score": 5,  "label": "2차사고",  "level": "양호" }
    },
    "top_drivers": [
      { "feature": "FIRE_HOUR", "feature_kr": "발화시간", "importance": 0.1523, "value": 14 },
      "..."
    ],
    "ood": { "is_ood": false, "confidence": "high", "warnings": [] }
  },

  "sop": {
    "response_stage": 3,
    "stage_kr": "능동대응",
    "reason": "[SOP 106] 고층 건물 내부진입 → 능동대응",
    "required_actions": ["초기 상황보고 [SOP 101]", "특수대 투입 [SOP 105]", "상황 보고 갱신"],
    "sop_references": ["SOP 101", "SOP 106"],
    "confidence": "high",
    "source": "llm_sop",
    "guardrail_corrected": false,
    "resources": "소방대 2개 중대 이상 + 특수대",
    "command_level": "소방본부장급",
    "disclaimer": "AI 참고용 — 최종 판단은 현장 지휘관에게 있습니다"
  },

  "can_card": {
    "stage": 3,
    "stage_label": "3단계 능동대응",
    "stage_color": "#f97316",
    "stage_kr": "능동대응",
    "source": "llm_sop",
    "conditions": [
      { "tag": "ML", "text": "화재 위험도 65.3% — 고위험" },
      { "tag": "구조", "text": "건물구조: 철근콘크리트조" },
      { "tag": "SOP", "text": "[SOP 106] 고층 건물 내부진입 → 능동대응" }
    ],
    "actions": ["초기 상황보고 [SOP 101]", "특수대 투입 [SOP 105]", "상황 보고 갱신"],
    "needs": [
      { "label": "자원", "value": "소방대 2개 중대 이상 + 특수대" },
      { "label": "지휘", "value": "소방본부장급" },
      { "label": "SOP", "value": "SOP 101, SOP 106" },
      { "label": "소요시간", "value": "2345ms" },
      { "label": "LLM 신뢰도", "value": "HIGH" },
      { "label": "면책", "value": "AI 참고용 — 최종 판단은 현장 지휘관에게 있습니다" }
    ]
  }
}
```

---

## 4. Stage A — 자연어 파싱

> 파일: `parser/natural_language_parser.py`

### 4.1 파싱 전략

```
사용자 입력
  │
  ├─[1차] Ollama LLM 호출 (qwen3:8b, temperature=0.1, timeout=30s)
  │   ├─ 성공 → JSON 파싱 → incident_data 변환
  │   │         + LLM이 address 미반환 시 → _extract_address() 폴백
  │   └─ 실패 → 규칙 기반 폴백으로 전환
  │
  └─[2차] 규칙 기반 파서 (키워드 매칭 + 정규식)
      ├─ 건물유형 감지 (아파트, 공장, 상점, 주택 등)
      ├─ 위험물질 감지 (화학, 유류, 가스 등)
      ├─ 환경 감지 (강풍, 야간, 연기, 화염 등)
      ├─ 인원 추출 (정규식: "N명")
      └─ _extract_address() → 주소/랜드마크 추출
```

### 4.2 LLM 페르소나 (Stage A)

- **역할**: 소방 신고 상황 분석기
- **목표**: 자유형 신고 문장 → 구조화 JSON 변환
- **제약**: 설명문 없이 JSON만 출력, 누락값은 null/기본값

### 4.3 주소 추출 로직 (`_extract_address`)

```
입력 텍스트
  │
  ├─ 도로명 주소 패턴: [시/도/군/구] + [로/길] + [번호]
  ├─ 지번 주소 패턴:   [시/도/군/구] + [동/리] + [지번]
  └─ 랜드마크 패턴:    ~시청, ~역, ~대학교, ~병원, ~공항, ~터미널 등
  │
  ├─ 매칭 후 검증: 층수("5층") 패턴이 혼입되지 않았는지 확인
  └─ 반환: 추출된 주소 문자열 또는 None
```

### 4.4 파싱 출력 구조

```python
{
    "status": "success",
    "confidence": 0.85,          # LLM=0.8~0.9, 규칙=0.6
    "source": "local_llm",       # "local_llm" | "rule_based"
    "incident_data": {            # ML 입력용 중간 데이터
        "BLDG_STRCTR_NM": "철근콘크리트조",
        "GRND_NOFL": 5,
        "BLDG_GFA": 1000,
        "FIRE_TYPE_NM": "건축,구조물",
        "FIRE_MONTH": 3,
        "FIRE_HOUR": 14,
        # ...
    },
    "extraction_notes": ["주거용 건물 감지", "연기 관련 키워드"],
    "warnings": ["다수 인원 의심"],
    "extracted_address": "대전시청",
    "raw_input": "대전시청 5층 화재발생"
}
```

---

## 5. 주소 추출 → 지오코딩 → 기상 조회

### 5.1 지오코딩 파이프라인

> 파일: `api/geocoding.py`

```
extracted_address ("대전시청")
  │
  ├─[1] 도로명 주소 검색 (ROAD)
  │   api.vworld.kr/req/address?type=ROAD
  │   └─ 실패 →
  │
  ├─[2] 지번 주소 검색 (PARCEL)
  │   api.vworld.kr/req/address?type=PARCEL
  │   └─ 실패 →
  │
  ├─[3] 장소명/키워드 검색
  │   api.vworld.kr/req/search?type=place
  │   └─ 실패 →
  │
  └─[4] 단순화 재시도 (복합 장소명의 경우)
      "목원대학교 공학관" → "목원대학교"
      api.vworld.kr/req/search?type=place
```

**출력**: `{ lat, lng, full_address }` 또는 `None`

### 5.2 기상 조회 파이프라인

> 파일: `api/weather.py`

```
좌표 (lat, lng)
  │
  ├─ 위경도 → LCC 격자 좌표 변환 (Lambert Conformal Conic)
  │   _latlon_to_grid(lat, lng) → (nx, ny)
  │
  ├─ 기상청 초단기예보 API 호출
  │   apihub.kma.go.kr/api/.../getUltraSrtFcst
  │   ?authKey=...&nx=...&ny=...
  │
  └─ 응답 파싱
      → { temperature, humidity, wind_speed, wind_direction, rainfall, sky, rain_type }
```

### 5.3 기상 데이터 → ML 피처 주입

```python
# app.py에서 실행
incident["HR_UNIT_ARTMP"] = weather["temperature"]    # 기온 → ML 피처
incident["HR_UNIT_HUM"]   = weather["humidity"]        # 습도 → ML 피처
incident["HR_UNIT_WSPD_INFO"] = wind_speed_to_bucket(weather["wind_speed"])
# wind_speed_to_bucket: 1.0 m/s → "1~3 m/s" (범주형 변환)
```

---

## 6. Stage B — ML 추론 (XGBoost)

> 파일: `sop/sop_llm_inference.py` — `run_inference()`, `ensure_feature_frame()`

### 6.1 모델 개요

| 항목 | 값 |
|------|---|
| 알고리즘 | XGBoost (XGBClassifier) |
| 학습 데이터 | 2019~2023 전국 화재 현황 CSV |
| 피처 수 | 33개 (범주형 8 + 수치형 8 + 이진형 3 + 파생 14) |
| 라벨 정의 | 사망>0 OR 부상≥2 OR 재산피해≥1000만원 → 1(고위험) |
| 모델 파일 | `models/xgboost_fire_model.pkl` |
| 인코더 파일 | `models/label_encoders.pkl` |

### 6.2 피처 33개 상세

#### 범주형 8개 (LabelEncoder 변환)

| 피처명 | 한국어명 | 예시값 |
|--------|----------|--------|
| `BLDG_STRCTR_NM` | 건물 구조 | 철근콘크리트조, 목조, 철골조, 샌드위치패널조, 컨테이너조 |
| `HR_UNIT_WSPD_INFO` | 풍속 | 1~3 m/s, 3~5, 5~7, 7~9, 9~12, 12 m/s 이상 |
| `DOW_NM` | 요일 | 월, 화, 수, 목, 금, 토, 일 |
| `FIRE_TYPE_NM` | 화재유형 | 건축/구조물, 자동차/철도, 임야, 기타 |
| `FCLT_PLC_LCLSF_NM` | 시설장소 대분류 | 주거, 산업, 교육, 의료, 판매, 공공, 생활서비스 |
| `FCLT_PLC_MCLSF_NM` | 시설장소 중분류 | 아파트, 공장, 음식점 등 |
| `IGTN_HTSRC_NM` | 발화열원 | 작동기기, 담뱃불, 불꽃, 방화, 미상 |
| `IGTN_DMNT_LCLSF_NM` | 발화물질 | 전기, 유류, 가스, 기타 |

#### 수치형 8개

| 피처명 | 한국어명 | 단위/범위 |
|--------|----------|-----------|
| `GRND_NOFL` | 지상 층수 | 정수 |
| `UDGD_NOFL` | 지하 층수 | 정수 |
| `BLDG_GFA` | 연면적 | m² |
| `BTTM_AREA` | 바닥면적 | m² |
| `HR_UNIT_HUM` | 습도 | % |
| `HR_UNIT_ARTMP` | 기온 | °C |
| `FIRE_MONTH` | 발생 월 | 1~12 |
| `FIRE_HOUR` | 발생 시 | 0~23 |

#### 이진형 3개

| 피처명 | 한국어명 | 값 |
|--------|----------|---|
| `MUB_YN` | 다중이용업소 | Y/N → 1/0 |
| `FIRE_INSRNC_OBLG_TRGT_YN` | 화재보험 의무대상 | Y/N → 1/0 |
| `ARSON_MNG_TRGT_YN` | 방화감시 대상 | Y/N → 1/0 |

#### 파생 14개 (자동 계산)

| 피처명 | 한국어명 | 생성 조건 |
|--------|----------|-----------|
| `NIGHT_FLAG` | 야간 | FIRE_HOUR ≥ 21 또는 < 6 |
| `EARLY_MORNING` | 새벽 | FIRE_HOUR 0~5 |
| `PEAK_HOUR` | 피크시간 | FIRE_HOUR 10~19 |
| `SEASON` | 계절 | 0=겨울(12,1,2) 1=봄 2=여름 3=가을 |
| `IS_HIGH_RISE` | 고층 | GRND_NOFL ≥ 15 |
| `SUPER_HIGH_RISE` | 초고층 | GRND_NOFL ≥ 30 |
| `IS_LARGE_BUILDING` | 대형건물 | BLDG_GFA ≥ 5,000 |
| `IS_SUPER_LARGE` | 초대형건물 | BLDG_GFA ≥ 20,000 |
| `HIGH_RISK_STRUCT` | 고위험구조 | 목조/샌드위치패널조/컨테이너조/연와조 |
| `LOW_HUMIDITY` | 저습도 | HR_UNIT_HUM < 30 |
| `VERY_LOW_HUMIDITY` | 초저습도 | HR_UNIT_HUM < 20 |
| `STRONG_WIND` | 강풍 | 9~12 / 12+ / 18+ m/s |
| `EXTREME_WIND` | 극강풍 | 12+ / 18+ m/s |
| `COMPOSITE_RISK` | 복합위험도 | IS_HIGH_RISE + STRONG_WIND + NIGHT_FLAG + HIGH_RISK_STRUCT |

### 6.3 피처 프레임 구성 흐름

```
incident_data (파서 출력)
  │
  ├─[1] 범주형 → LabelEncoder.transform() (미지 값 → 첫 번째 클래스)
  ├─[2] 수치형 → float/int 안전 변환 (실패 시 0)
  ├─[3] 이진형 → "Y"/"N" → 1/0
  ├─[4] 파생 피처 자동 계산 (위 표 참조)
  └─[5] pd.DataFrame(33 columns) 생성 → model.predict_proba()
```

### 6.4 4축 위험도 계산

| 축 | 가산 요소 (점수) |
|---|---|
| **인명위험** | 야간(+30), 고층(+25), 초고층(+20), 피크시간(+15), ML확률×10 |
| **연소확대** | 고위험구조(+30), 강풍(+25), 극강풍(+15), 저습도(+15), 초저습도(+10), ML확률×5 |
| **붕괴/구조** | 고층(+25), 초고층(+25), 대형(+20), 초대형(+15), ML확률×15 |
| **2차사고** | 강풍(+20), 극강풍(+15), 야간(+20), 고위험구조(+15), min(COMPOSITE×10, 30) |

레벨 기준: ≥60 **위험** / 30~59 **주의** / <30 **양호** (각 축 최대 100)

### 6.5 Top Driver 분석

XGBoost `feature_importances_` 기준 상위 5개 피처를 한국어 라벨과 함께 반환:
```json
[
  { "feature": "FIRE_HOUR", "feature_kr": "발화시간", "importance": 0.1523, "value": 14 },
  { "feature": "GRND_NOFL", "feature_kr": "지상층수", "importance": 0.1201, "value": 5 }
]
```

### 6.6 OOD 탐지

| 조건 | 경고 메시지 |
|------|-------------|
| `GRND_NOFL > 50` | "지상 N층 — 학습 데이터 범위 초과" |
| `BLDG_GFA > 50000` | "연면적 Nm² — 학습 데이터 범위 초과" |
| `HR_UNIT_HUM < 10` | "습도 N% — 극단적 저습도" |
| 학습셋에 없는 건물구조 | "건물구조 'X' — 학습 데이터에 없는 유형" |

OOD 감지 시 `ood.is_ood=true`, `ood.confidence="low"`, CAN Card conditions에 OOD 경고 추가.

---

## 7. Stage C — SOP LLM 판정

> 파일: `sop/sop_llm_inference.py` — `call_ollama_sop()`

### 7.1 LLM 호출 구조

```
┌─ System Prompt ──────────────────────────────────────────┐
│  SOP 101-110 지휘통제절차 전문 (sop_context.py)          │
│  대응단계 1-5 발령 기준 (RESPONSE_STAGE_GUIDE)           │
│  판정 규칙 5개 (Guardrail)                               │
│  강제 JSON 출력 스키마                                   │
└──────────────────────────────────────────────────────────┘

┌─ User Prompt ────────────────────────────────────────────┐
│  ML 위험확률: 0.6532 (65.3%)                             │
│  건물구조: 철근콘크리트조, 층수: 5층, 연면적: 1000m²    │
│  풍속/습도/시간대/야간여부/고층여부/강풍여부 등           │
└──────────────────────────────────────────────────────────┘

┌─ Ollama 호출 옵션 ───────────────────────────────────────┐
│  model: qwen3:8b                                         │
│  temperature: 0.2                                        │
│  num_predict: 300                                        │
│  num_ctx: 4096                                           │
│  think: false                                            │
│  stream: false                                           │
│  timeout: 120초                                          │
└──────────────────────────────────────────────────────────┘
```

### 7.2 LLM 출력 JSON

```json
{
  "response_stage": 3,
  "reason": "[SOP 106] 고층 건물 내부진입 → 능동대응",
  "required_actions": ["초기 상황보고 [SOP 101]", "특수대 투입 [SOP 105]"],
  "sop_references": ["SOP 101", "SOP 106"],
  "confidence": "high"
}
```

### 7.3 Guardrail (정합성 보정)

| # | 규칙 |
|---|------|
| 1 | SOP 문서 밖 지식/추측/일반 상식 사용 **금지** |
| 2 | 모든 판정에 **[SOP 1XX]** 형식 근거 태깅 **강제** |
| 3 | ML ≥ 0.70 && stage < 3 → **3단계로 상향** / ML < 0.30 && stage ≥ 4 → **3단계로 하향** |
| 4 | SOP 문서에 없는 조치 **생성 금지** |
| 5 | **AI 참고용** 면책 유지 — 최종 판단은 지휘관 |

### 7.4 SOP 대응단계 메타데이터

| 단계 | 명칭 | 자원 | 지휘 | SOP 범위 | 색상 |
|------|------|------|------|---------|------|
| 1 | 초기대응 | 선착대만 (소방차 2~3대) | 선착대장 | SOP 101-103 | `#22c55e` |
| 2 | 기본출동 | 소방대 1개 중대 규모 | 소방서장급 | SOP 104-105 | `#f59e0b` |
| 3 | 능동대응 | 소방대 2개 중대 + 특수대 | 소방본부장급 | SOP 105-106 | `#f97316` |
| 4 | 광역지원 | 광역 긴급구조기관 총동원 | 시도통제단장 | SOP 101-110 | `#ef4444` |
| 5 | 재난위기 | 중앙 긴급구조 개입 | 중앙통제단장 | SOP 101-115 | `#dc2626` |

### 7.5 LLM 실패 시

LLM이 JSON을 반환하지 못하거나 Ollama 연결 실패 시:
```json
{
  "error": true,
  "error_message": "[SOP-LLM] LLM 판정 실패 — ...",
  "source": "llm_failed",
  "response_stage": 0,
  "stage_kr": "판정 실패"
}
```
프론트엔드에서 에러 안내 필요.

---

## 8. CAN Card 조립

> 파일: `app.py` — `_build_can_card()`

### 8.1 Conditions (상황)

| 조건 | tag | 생성 기준 |
|------|-----|-----------|
| ML 위험도 | `ML` | 항상 생성 |
| 건물구조 | `구조` | BLDG_STRCTR_NM 존재 시 |
| 고층 경고 | `위험` | GRND_NOFL ≥ 15 |
| 기상 경고 | `기상` | 풍속 9+ m/s |
| SOP 판정 이유 | `SOP` | sop.reason 존재 시 |
| OOD 경고 | `OOD` | ood.is_ood = true |

### 8.2 Actions (조치)

SOP LLM이 판정한 `required_actions` 목록 (최대 3개, 각 50자 이내).

### 8.3 Needs (소요)

| label | 출처 |
|-------|------|
| 자원 | sop.resources |
| 지휘 | sop.command_level |
| SOP | sop.sop_references (콤마 구분) |
| 소요시간 | elapsed_ms |
| LLM 신뢰도 | sop.confidence (HIGH/MEDIUM/LOW) |
| 정합성 보정 | Guardrail 적용 시 "적용됨" |
| 면책 | "AI 참고용 — 최종 판단은 현장 지휘관에게 있습니다" |

---

## 9. 건물 위험도 분석 파이프라인

> 파일: `services/risk_analyzer.py`, `api/vworld.py`, `api/firewater.py`

### 9.1 전체 흐름

```
POST /api/building-risk { lat, lng }
  │
  ├─[1] V-WORLD WFS 건물 검색
  │     bbox = (lat±0.005, lng±0.005)
  │     typename: dt_d010, maxFeatures: 50
  │     → 건물 목록 (층수, 높이, 면적, 용도, 위반여부)
  │
  ├─[2] 최근접 유효 건물 선택
  │     haversine 거리 + 빈 데이터 건물 제외
  │     → building dict
  │
  ├─[3] 소방용수시설 검색 (CSV 캐시)
  │     bbox 프리필터 → haversine 정밀 계산
  │     반경 500m 내 소화전 목록
  │     → nearest_hydrant (가장 가까운 소화전)
  │
  └─[4] 위험점수 산출
        규칙 기반 합산 (0~100)
```

### 9.2 위험점수 산출 규칙

| 조건 | 점수 |
|------|------|
| 지상 10층 이상 | +40 |
| 지상 5~9층 | +20 |
| 지하층 존재 | +15 |
| 높이 30m 이상 | +20 |
| 위반건축물 (Y) | +30 |
| 연면적 3,000m² 이상 | +10 |
| 소화전 100m 초과 또는 없음 | +20 |

**최대 100점**, 레벨: >60 **HIGH** / 30~60 **MEDIUM** / <30 **LOW**

### 9.3 응답 구조

```json
{
  "building": {
    "name": "대전광역시청",
    "floors_above": 12,
    "floors_below": 2,
    "height_m": 48.5,
    "area_m2": 3200,
    "total_area_m2": 15000,
    "purpose_code": "03000",
    "is_violation": false,
    "coordinates": [[[...]]]
  },
  "risk_score": 55,
  "risk_level": "MEDIUM",
  "nearest_hydrant": {
    "distance_m": 85,
    "water_pressure": "미확인",
    "facility_type": "소화전",
    "center_name": "둔산소방서"
  },
  "commander_notes": "고층건물(12층), 지하 2층, 대형(15000m²), 인근 소화전 85m"
}
```

---

## 10. 외부 API 연동

### 10.1 V-WORLD 지오코딩

| 항목 | 값 |
|------|---|
| 파일 | `api/geocoding.py` |
| 주소 검색 | `https://api.vworld.kr/req/address` |
| 장소 검색 | `https://api.vworld.kr/req/search` |
| 인증 | `VWORLD_KEY` (config/.env) |
| CRS | EPSG:4326 |
| 폴백 순서 | ROAD → PARCEL → Place → 단순화 재시도 |
| timeout | 5초 |

### 10.2 기상청 초단기예보

| 항목 | 값 |
|------|---|
| 파일 | `api/weather.py` |
| API | `https://apihub.kma.go.kr/api/typ02/openApi/VilageFcstInfoService_2.0/getUltraSrtFcst` |
| 인증 | `KMA_AUTH_KEY` (config/.env) — `authKey` 파라미터 |
| 격자변환 | Lambert Conformal Conic (위경도 → nx, ny) |
| 카테고리 | T1H(기온), REH(습도), WSD(풍속), VEC(풍향), RN1(강수), SKY(하늘), PTY(강수형태) |
| timeout | 5초 |

### 10.3 V-WORLD 건물 GIS

| 항목 | 값 |
|------|---|
| 파일 | `api/vworld.py` |
| API | `https://api.vworld.kr/ned/wfs/getBldgisSpceWFS` |
| typename | `dt_d010` |
| CRS | EPSG:4326 |
| bbox | lat±0.005, lng±0.005 |
| maxFeatures | 50 |
| 인증 | `VWORLD_KEY` |

### 10.4 소방용수시설

| 항목 | 값 |
|------|---|
| 파일 | `api/firewater.py` |
| 데이터 | `소방청_소방용수시설_20240207.csv` (약 20만 건) |
| 로딩 | 모듈 캐시 1회 적재 (메모리) |
| 검색 | bbox 프리필터 → haversine 정밀 계산 |
| 기본 반경 | 500m |

### 10.5 Ollama (로컬 LLM)

| 항목 | 값 |
|------|---|
| 엔드포인트 | `{OLLAMA_BASE_URL}/api/chat` (기본: `http://localhost:11434/api/chat`) |
| 모델 | `OLLAMA_MODEL` (기본: `qwen3:8b`) |
| Stage A | temperature=0.1, timeout=30초 |
| Stage C | temperature=0.2, num_predict=300, num_ctx=4096, think=false, timeout=120초 |

---

## 11. 프론트엔드 (React)

### 11.1 기술 스택

| 항목 | 기술 |
|------|------|
| 프레임워크 | React 18 + Vite |
| UI 라이브러리 | MUI (Material UI) v6 |
| 상태 관리 | React Context (AnalysisContext) |
| 지도 | V-WORLD Map API (OpenLayers 3 기반) |
| API 통신 | fetch (Vite 프록시 경유) |

### 11.2 페이지/컴포넌트 구조

```
App.jsx
  └─ AnalysisProvider (전역 상태)
       └─ DashboardPage.jsx (메인 레이아웃)
            ├─ Sidebar.jsx (네비게이션)
            │
            ├─ [탭: 신고 접수]    IncidentInputPage.jsx
            │   └─ 사용자 입력 → analyze() 호출
            │
            ├─ [탭: 대시보드]     (renderDashboardContent)
            │   ├─ TopStatusBar.jsx    — 주소, 시각, 기상, 사건번호
            │   ├─ TimelinePanel.jsx   — 신고내용 + AI 분석 결과 타임라인
            │   ├─ InfoCard.jsx × 4    — 대상물/건축물대장/출동지리/AI분석
            │   └─ BottomMetrics.jsx   — 처리단계 진행률, 신뢰도
            │
            ├─ [탭: 엔티티 구조화]  EntityStructuringPage.jsx
            ├─ [탭: 규칙 위험경고]  RuleRiskPage.jsx
            ├─ [탭: ML 리스크]     MlRiskDashboardPage.jsx
            ├─ [탭: LLM CAN]      LlmCanGenerationPage.jsx
            │
            └─ [탭: P119/M119]    DisplaySurfacePage.jsx
                └─ VWorldMap.jsx   — V-WORLD 지도 + 마커
```

### 11.3 네비게이션 (navItems.jsx)

| id | label | 설명 |
|---|---|---|
| `incidentInput` | 신고 접수 / AI 분석 | 사용자 입력 폼 |
| `dashboard` | 대시보드 | 전체 현황 한눈에 |
| `entityStructuring` | 엔티티 추출 및 상황 구조화 | 파싱 결과 시각화 |
| `ruleRisk` | 규칙 기반 위험 경고 | 규칙 점수 + SOP 매칭 |
| `mlRisk` | 머신러닝 리스크 점수 대시보드 | ML 확률 + 4축 + Top Driver |
| `llmCan` | LLM CAN 생성 | CAN Card 시각화 |
| `display` | P119/M119 표출 화면 | 현장 지휘용 지도 + 모바일 |

### 11.4 AnalysisContext 상태

```javascript
{
  data,          // FastAPI 전체 응답 (parsing, location, weather, ml, sop, can_card)
  buildingData,  // building-risk 응답 (building, risk_score, nearest_hydrant 등)
  userInput,     // 사용자 원본 입력 텍스트
  loading,       // 분석 진행 중 여부
  error,         // 에러 메시지
  analyzedAt,    // 분석 완료 시각 (Date 객체)
  analyze(),     // 분석 실행 함수
  clear()        // 상태 초기화 함수
}
```

`analyze()` 호출 시 자동 동작:
1. `POST /api/incidents` → 전체 응답 → `data` 저장
2. `data.location.geocoded=true`면 → `POST /api/building-risk` 자동 호출 → `buildingData` 저장

### 11.5 대시보드 InfoCard 데이터 바인딩

| InfoCard | 라이브 데이터 소스 | 폴백 (데이터 없을 시) |
|----------|-------------------|---------------------|
| 대상물 정보 | `data.parsing.incident_labels` | 하드코딩 기본값 |
| 건축물대장 | `buildingData.building` | 하드코딩 기본값 |
| 출동/지리 정보 | `buildingData.nearest_hydrant`, `buildingData.risk_level` | 하드코딩 기본값 |
| AI 분석 결과 | `data.ml.risk_probability`, `data.can_card`, `data.ml.ood` | 하드코딩 기본값 |

---

## 12. 데이터베이스 (SQLite)

> 파일: `ai_fire_command_and_control/server/src/db.js`
> 경로: `ai_fire_command_and_control/server/data/app.db`

### 12.1 ERD

```
┌─ incidents ─────────────┐     ┌─ can_cards ──────────────┐
│ id (PK, AUTOINCREMENT)  │     │ id (PK, AUTOINCREMENT)   │
│ reporter_text TEXT       │◀───▶│ incident_id (FK)         │
│ address TEXT             │     │ conditions_json TEXT      │
│ status TEXT              │     │ actions_json TEXT         │
│ created_at TEXT          │     │ needs_json TEXT           │
│ updated_at TEXT          │     │ sop_json TEXT             │
└─────────────────────────┘     │ priority TEXT             │
                                │ risk_score INTEGER        │
┌─ extracted_entities ────┐     │ rationale TEXT            │
│ id (PK, AUTOINCREMENT)  │     │ llm_used INTEGER         │
│ incident_id (FK)        │     │ created_at TEXT           │
│ entity_key TEXT          │     └──────────────────────────┘
│ entity_value TEXT        │
│ confidence REAL          │     ┌─ analysis_logs ──────────┐
│ source TEXT              │     │ id (PK, AUTOINCREMENT)   │
│ created_at TEXT          │     │ incident_id (FK)         │
└─────────────────────────┘     │ stage TEXT               │
                                │ input_json TEXT           │
                                │ output_json TEXT          │
                                │ latency_ms INTEGER        │
                                │ status TEXT               │
                                │ error_message TEXT        │
                                │ created_at TEXT           │
                                └──────────────────────────┘
```

### 12.2 인시던트 상태 머신

```
RECEIVED → ANALYZING → COMPLETED
                    └→ FAILED
```

---

## 13. 환경변수

### 13.1 FastAPI (`config/.env`)

| 변수명 | 설명 | 기본값 |
|--------|------|--------|
| `OLLAMA_BASE_URL` | Ollama 서버 주소 | `http://localhost:11434` |
| `OLLAMA_MODEL` | LLM 모델명 | `qwen3:8b` |
| `VWORLD_KEY` | V-WORLD API 키 (건물 GIS + 지오코딩) | - |
| `KMA_AUTH_KEY` | 기상청 초단기예보 인증키 | - |
| `PUBLIC_DATA_KEY` | 공공데이터포털 키 (예비) | - |
| `MODEL_PATH` | XGBoost 모델 경로 | `models/xgboost_fire_model.pkl` |
| `ENCODER_PATH` | LabelEncoder 경로 | `models/label_encoders.pkl` |
| `PORT` | FastAPI 서버 포트 | `8000` |

### 13.2 Node.js Express (`ai_fire_command_and_control/server/.env`)

| 변수명 | 설명 | 기본값 |
|--------|------|--------|
| `PORT` | Express 서버 포트 | `3000` |
| `DB_PATH` | SQLite DB 경로 | `./data/app.db` |
| `ML_SERVER_URL` | FastAPI 분석 엔드포인트 | `http://127.0.0.1:8000/api/analyze` |
| `ML_TIMEOUT_MS` | FastAPI 호출 타임아웃 | `120000` (2분) |

---

## 14. 프로젝트 디렉토리 구조

```
ML_setting/
├── app.py                                      # FastAPI 메인 서버
├── requirements.txt                            # Python 의존성
├── 소방청_소방용수시설_20240207.csv             # 소방용수 CSV (~20만 건)
│
├── config/
│   ├── .env                                    # 환경변수 (API 키, Ollama 설정)
│   └── 26.3. 재난현장 표준작전절차(SOP).pdf     # SOP 원본 문서
│
├── parser/                                     # Stage A: 자연어 파싱
│   ├── __init__.py
│   ├── natural_language_parser.py              # LLM + 규칙 기반 파서
│   └── stt_processor.py                        # STT 전처리 (음성→텍스트)
│
├── sop/                                        # Stage B+C: ML 추론 + SOP 판정
│   ├── __init__.py
│   ├── sop_llm_inference.py                    # run_inference(), XGBoost, Ollama SOP
│   ├── sop_context.py                          # SOP 101-110 텍스트 + 대응단계 기준
│   └── sop_rules_extended.py                   # 확장 SOP 규칙 (R1-R30+)
│
├── api/                                        # 외부 API 클라이언트
│   ├── __init__.py
│   ├── geocoding.py                            # V-WORLD 지오코딩 + 장소검색
│   ├── weather.py                              # 기상청 초단기예보
│   ├── vworld.py                               # V-WORLD WFS 건물 검색
│   └── firewater.py                            # 소방용수시설 CSV 검색
│
├── services/                                   # 비즈니스 로직
│   ├── __init__.py
│   └── risk_analyzer.py                        # 건물 위험도 분석 (통합)
│
├── models/                                     # ML 모델 파일
│   ├── xgboost_fire_model.pkl                  # XGBoost 이진 분류 모델
│   └── label_encoders.pkl                      # 범주형 피처 인코더
│
├── scripts/                                    # 유틸리티 스크립트
│   ├── retrain_model.py                        # 모델 재학습
│   ├── test_flow.py                            # 전체 파이프라인 테스트
│   └── test_building_risk.py                   # 건물 위험도 테스트
│
├── data/                                       # 데이터 파일
│   ├── preprocessed_fire_data_v2.csv           # 전처리된 학습 데이터
│   └── 전국 화재 현황/                          # 원본 화재 데이터 (2019-2023)
│
├── docs/
│   └── SYSTEM_DOCUMENTATION.md                 # 이 문서
│
├── frontend/
│   └── index.html                              # 레거시 프론트엔드 (FastAPI 직접 서빙)
│
└── ai_fire_command_and_control/                # React 프론트엔드 + Node.js 브리지
    ├── index.html                              # Vite 진입점 (V-WORLD Map 스크립트 포함)
    ├── vite.config.js                          # Vite 설정 (프록시: /api → :3000)
    ├── package.json
    │
    ├── server/                                 # Node.js Express 브리지 서버
    │   ├── .env                                # Node.js 환경변수
    │   ├── package.json
    │   └── src/
    │       ├── index.js                        # Express 서버 (포트 3000)
    │       ├── pipeline.js                     # 분석 파이프라인 조율 + DB 저장
    │       ├── ml_service.js                   # FastAPI 호출 (타임아웃, 패스스루)
    │       └── db.js                           # SQLite 스키마 + prepared statements
    │
    └── src/                                    # React 소스
        ├── App.jsx                             # 루트 (AnalysisProvider 래핑)
        ├── main.jsx                            # Vite 엔트리
        │
        ├── context/
        │   └── AnalysisContext.jsx              # 전역 상태 (data, buildingData, analyze)
        │
        ├── services/
        │   └── api.js                          # API 호출 (analyzeIncident, fetchBuildingRisk)
        │
        └── components/
            ├── DashboardPage.jsx               # 메인 레이아웃 + 탭 라우팅
            ├── Sidebar.jsx                     # 좌측 네비게이션
            ├── navItems.jsx                    # 네비게이션 항목 정의 (7개 탭)
            ├── TopStatusBar.jsx                # 주소/시각/기상/사건번호
            ├── TimelinePanel.jsx               # 신고→분석 타임라인
            ├── InfoCard.jsx                    # 정보 카드 (범용)
            ├── BottomMetrics.jsx               # 처리단계 진행률
            ├── IncidentInputPage.jsx           # 신고 입력 폼
            ├── EntityStructuringPage.jsx       # 엔티티 추출 시각화
            ├── RuleRiskPage.jsx                # 규칙 기반 위험 경고
            ├── MlRiskDashboardPage.jsx         # ML 리스크 대시보드
            ├── LlmCanGenerationPage.jsx        # LLM CAN Card 시각화
            ├── DisplaySurfacePage.jsx          # P119/M119 표출 (지도 포함)
            └── VWorldMap.jsx                   # V-WORLD 지도 래퍼 (OpenLayers 3)
```

---

## 15. 실행 및 테스트

### 15.1 서버 시작 (3개 모두 필요)

```bash
# 터미널 1: FastAPI (AI 엔진)
cd ML_setting
source venv/bin/activate
python app.py
# → http://localhost:8000

# 터미널 2: Node.js Express (브리지)
cd ML_setting/ai_fire_command_and_control/server
node src/index.js
# → http://localhost:3000

# 터미널 3: React (프론트엔드)
cd ML_setting/ai_fire_command_and_control
npm run dev
# → http://localhost:5173
```

**사전 조건**: Ollama가 실행 중이어야 함 (`ollama serve`)

### 15.2 헬스 체크

```bash
# FastAPI
curl http://localhost:8000/health
# → {"status":"ok"}

# Node.js
curl http://localhost:3000/api/health
# → {"ok":true,"service":"ai-fire-command-backend"}
```

### 15.3 신고 분석 테스트

```bash
# Node.js 브리지 경유 (프론트엔드와 동일 경로)
curl -X POST http://localhost:3000/api/incidents \
  -H 'Content-Type: application/json' \
  -d '{"transcript": "대전시청 5층에서 화재발생, 연기 많음"}'

# FastAPI 직접 호출
curl -X POST http://localhost:8000/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"user_input": "공장 창고에서 폭발 후 화재, 야간 강풍 상황"}'
```

### 15.4 건물 위험도 테스트

```bash
curl -X POST http://localhost:8000/api/building-risk \
  -H 'Content-Type: application/json' \
  -d '{"lat": 36.3505, "lng": 127.3847}'
```

### 15.5 SOP 컨텍스트 조회

```bash
curl http://localhost:8000/api/sop-context
```

### 15.6 모델 재학습

```bash
source venv/bin/activate
python scripts/retrain_model.py
# 산출물: models/xgboost_fire_model.pkl, models/label_encoders.pkl
```

---

## 16. 운영 주의사항

### 16.1 에러 시나리오 및 대응

| 시나리오 | 영향 | 대응 |
|----------|------|------|
| Ollama 연결 실패 | Stage A: 규칙 기반 폴백, Stage C: sop.error=true | Ollama 서비스 확인 (`ollama serve`) |
| V-WORLD 지오코딩 실패 | location.geocoded=false, 기상/건물 조회 불가 | VWORLD_KEY 확인, 주소 형식 확인 |
| 기상청 API 실패 | weather=null, ML에 기본 기상값 사용 | KMA_AUTH_KEY 확인, API 할당량 확인 |
| FastAPI 타임아웃 (120s) | Node.js 폴백 CAN Card (priority=MEDIUM, riskScore=50) | Ollama 모델 로딩 확인, GPU 상태 |
| OOD 감지 | ml.ood.confidence="low" | CAN Card에 경고 표시, 지휘관 주의 |

### 16.2 성능 참고

- LLM 호출 2회 (Stage A + Stage C): 전체 소요의 대부분
- XGBoost 추론: < 10ms
- V-WORLD/기상청 API: 각 1~3초
- 전체 파이프라인: 보통 3~15초 (LLM 응답 속도에 의존)

### 16.3 면책

**본 시스템의 모든 결과는 AI 참고용이며, 최종 의사결정 책임은 현장 지휘관에게 있다.**
