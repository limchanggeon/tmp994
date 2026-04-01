# AI Fire Command & Control Backend

오디오 신고를 받아 STT 처리 후 DB에 저장하고, 필요 시 ML/LLM 분석으로 연결하는 FastAPI 백엔드입니다.

핵심 흐름:

1. 프론트가 오디오 파일 업로드
2. 백엔드가 파일 저장 + Whisper STT 수행
3. STT 텍스트 및 파일 메타데이터 DB 저장
4. ML/LLM 서버 전송 또는 콜백 수신
5. 프론트가 통합 조회 API로 결과 확인

## 1) 이 프로젝트가 제공하는 기능

- 오디오 신고 업로드 API
- Whisper STT 연동 API (별도 STT 서버)
- SQLite 기반 사건/로그/분석결과 저장
- ML/LLM 동기 전송 + 비동기 콜백 저장
- 프론트 단일 조회용 통합 결과 API

제외 범위:

- 텍스트 직접 신고 입력 플로우
- 스트리밍 청크 기반 실시간 STT 플로우

## 2) 새 컴퓨터에서 설치/실행 (처음 세팅 가이드)

## 2-1. 사전 준비

- Python 3.10 이상 권장
- Git
- 인터넷 연결 (처음 실행 시 Whisper 모델 다운로드 가능)

## 2-2. 저장소 준비

```bash
git clone <repository-url>
cd ai_fire_command_and_control_backend
```

## 2-3. 가상환경 생성 및 활성화

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 2-4. 패키지 설치

STT/백엔드가 분리되어 있으므로 두 requirements를 모두 설치합니다.

```bash
pip install -r server/requirements.txt
pip install -r STT/requirements.txt
```

## 2-5. 환경변수 파일 생성

`.env.example`을 참고해서 루트에 `.env`를 생성합니다.

기본 예시:

```env
PORT=3001
DB_PATH=./data/app.db
UPLOAD_DIR=./data/uploads

STT_SERVER_URL=http://localhost:9000
STT_TIMEOUT_MS=30000

ML_SERVER_URL=http://localhost:8000/api/analyze
ML_TIMEOUT_MS=20000

STT_PORT=9000
STT_HOST=127.0.0.1
WHISPER_MODEL=large
WHISPER_DEVICE=cpu
```

## 2-6. 서버 실행 (터미널 2개)

터미널 A (STT 서버):

```bash
python STT/main.py
```

터미널 B (백엔드 서버):

```bash
python server/main.py
```

## 2-7. 정상 기동 확인

```bash
curl http://localhost:9000/health
curl http://localhost:3001/api/health
```

## 3) 프로젝트 구조와 파일 역할

```text
ai_fire_command_and_control_backend/
├─ .env                  # 로컬 실행용 환경변수 (커밋 금지)
├─ .env.example          # 환경변수 샘플
├─ README.md             # 현재 문서
├─ data/
│  ├─ app.db             # SQLite DB
│  └─ uploads/           # 업로드된 오디오 파일 저장 위치
├─ server/
│  ├─ main.py            # 백엔드 API 엔드포인트 진입점
│  ├─ db.py              # DB 스키마/CRUD
│  ├─ stt_service.py     # STT 서버 호출 클라이언트
│  ├─ ml_service.py      # ML/LLM 서버 호출/응답 정규화
│  ├─ requirements.txt   # 백엔드 의존성
│  └─ public/
│     └─ index.html      # 루트(/) 접근 시 표시 페이지
└─ STT/
   ├─ main.py            # Whisper STT API 서버
   ├─ whisper_handler.py # Whisper 로딩/추론 래퍼
   ├─ requirements.txt   # STT 의존성
   └─ data/              # 테스트용 음성/기타 데이터
```

## 4) 데이터 플로우 (End-to-End)

```text
[Frontend]
   |
   | 1) POST /api/reports/audio (multipart)
   v
[Backend: server/main.py]
   |-- incident 생성 (status=RECEIVED)
   |-- 파일 저장 (data/uploads)
   |-- 파일 메타 저장 (incident_files)
   |-- STT 호출 (STT_SERVER_URL -> /api/stt/upload)
   |-- STT 결과 저장 (stt_chunks, incidents.reporter_text)
   |-- 상태 갱신 (STT_DONE)
   |-- (옵션) ML 서버 호출 (ML_SERVER_URL)
   |     |-- 성공: ml_results 저장, can_cards/entities 저장, ANALYZED
   |     |-- 실패: ml_results error 저장, ML_FORWARD_FAILED
   v
[Frontend]
   |
   | 2) GET /api/incidents/{id}/result
   v
[통합 결과 표시]
```

비동기 콜백 플로우:

```text
[External ML/LLM]
   |
   | POST /api/ml/callback/{incident_id}
   v
[Backend]
   |-- ml_results 저장
   |-- can_card 정규화 가능하면 can_cards/entities 저장
   |-- 상태 갱신 (ANALYZED 또는 ML_CALLBACK_RECEIVED)
```

## 5) DB 테이블 설명 (실무 연동 관점)

- incidents: 사건 마스터 레코드, 상태값/최종 transcript
- incident_files: 업로드 원본 파일 메타데이터
- stt_chunks: STT 결과 텍스트 저장
- ml_results: ML/LLM 요청/응답 원문 저장
- can_cards: CAN Card 구조화 결과
- extracted_entities: 주요 추출값(priority/riskScore/rationale 등)
- analysis_logs: 처리 단계별 타임라인 로그

주요 상태(status) 예시:

- RECEIVED
- STT_DONE
- ML_REQUESTED
- ANALYZED
- ML_FORWARD_FAILED
- ML_CALLBACK_RECEIVED
- FAILED

## 6) API 명세 (프론트/외부 연동용)

기본 백엔드 주소: `http://localhost:3001`

### 6-1. 헬스 체크

```http
GET /api/health
```

응답 예시:

```json
{
  "ok": true,
  "service": "ai-fire-command-backend",
  "timestamp": "2026-03-27T10:20:30.123456"
}
```

### 6-2. 오디오 신고 접수

```http
POST /api/reports/audio
Content-Type: multipart/form-data
```

폼 필드:

- audio (필수): mp3/wav/mp4 등
- address (선택): 문자열 주소
- language (선택): 기본 `ko`
- send_to_ml (선택): 기본 `true`

curl 예시:

```bash
curl -X POST "http://localhost:3001/api/reports/audio" \
  -F "audio=@./STT/data/시나리오_1.wav" \
  -F "address=서울시 강남구" \
  -F "language=ko" \
  -F "send_to_ml=true"
```

응답 예시:

```json
{
  "incidentId": 12,
  "status": "ANALYZED",
  "transcript": "...",
  "mlRequested": true,
  "mlSaved": true
}
```

### 6-3. ML/LLM 콜백 수신

```http
POST /api/ml/callback/{incident_id}
Content-Type: application/json
```

권장 페이로드(정규화가 가장 쉬운 형태):

```json
{
  "can_card": {
    "conditions": ["..."],
    "actions": ["..."],
    "needs": ["..."],
    "sopChecklist": ["..."],
    "priority": "HIGH",
    "riskScore": 82,
    "rationale": "...",
    "llmUsed": 1
  }
}
```

다음 형태도 부분 지원:

- payload 자체가 can_card 구조인 경우
- `ml.risk_probability`, `sop.actions` 등을 포함한 구조인 경우

응답 예시:

```json
{
  "ok": true,
  "incidentId": 12,
  "saved": true,
  "canCardSaved": true
}
```

### 6-4. 프론트 통합 조회

```http
GET /api/incidents/{incident_id}/result
```

응답 필드:

- incident
- files
- sttChunks
- mlResult
- canCard
- entities
- timeline

## 7) 프론트 연동 방법

## 7-1. 기본 연동 순서

1. 오디오 업로드 (`POST /api/reports/audio`)
2. 응답에서 `incidentId` 확보
3. 결과 조회 (`GET /api/incidents/{incidentId}/result`)
4. 상태가 `ANALYZED`인지 확인 후 화면 렌더링

## 7-2. JavaScript 예시

```javascript
const API_BASE = "http://localhost:3001";

async function uploadReport(file, address) {
  const formData = new FormData();
  formData.append("audio", file);
  formData.append("address", address || "");
  formData.append("language", "ko");
  formData.append("send_to_ml", "true");

  const res = await fetch(`${API_BASE}/api/reports/audio`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) throw new Error(`upload failed: ${res.status}`);
  return res.json();
}

async function fetchIncidentResult(incidentId) {
  const res = await fetch(`${API_BASE}/api/incidents/${incidentId}/result`);
  if (!res.ok) throw new Error(`result fetch failed: ${res.status}`);
  return res.json();
}

async function runFlow(file, address) {
  const uploaded = await uploadReport(file, address);
  const incidentId = uploaded.incidentId;

  const result = await fetchIncidentResult(incidentId);
  console.log("incident", result.incident);
  console.log("stt", result.sttChunks);
  console.log("canCard", result.canCard);
}
```

참고:

- 현재 CORS는 전체 허용(`*`)이므로 로컬 개발 연동은 바로 가능합니다.
- 운영 배포 시 CORS origin 제한을 권장합니다.

## 8) 외부 ML/LLM 서버 연동 시 필요한 것

필수 항목:

- 백엔드 `.env`에 `ML_SERVER_URL` 설정
- ML 서버가 다음 요청을 처리 가능해야 함

백엔드 -> ML 요청 예시:

```json
{
  "incident_id": 12,
  "transcript": "신고 텍스트",
  "address": "서울시 강남구"
}
```

연동 방식은 두 가지:

1. 동기형: `POST /api/reports/audio` 시점에 ML 응답을 즉시 반환
2. 비동기형: 나중에 `POST /api/ml/callback/{incident_id}`로 푸시

실무 권장:

- 처리 시간이 긴 모델은 비동기 콜백 방식 권장
- 콜백 payload에 `can_card`를 포함하면 저장이 가장 안정적

## 9) 자주 발생하는 이슈와 점검 포인트

- STT 변환 실패:
  - `STT/main.py` 서버 기동 여부 확인
  - `STT_SERVER_URL` 설정 확인
- ML 저장 안 됨:
  - `ML_SERVER_URL` 도달 가능한지 확인
  - `send_to_ml=true` 여부 확인
  - 실패 시 `ml_results.status=ERROR`, `error_message` 확인
- DB 파일 위치 혼동:
  - `server/db.py`에서 레포 루트 기준 `DB_PATH` 사용
  - 기본 경로는 `./data/app.db`

## 10) 운영 전 체크리스트

- `.env` 값 환경별 분리 (dev/stage/prod)
- 업로드 파일 보관 정책(보관기간/암호화/백업) 수립
- CORS origin 제한
- 로그/DB 모니터링 설정
- ML 콜백 재시도 정책 설계
