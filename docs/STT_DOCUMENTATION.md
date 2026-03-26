# STT (Speech-to-Text) 파이프라인 — 기술 문서

> OpenAI Whisper 기반 음성 인식 → 한글 후처리 → 기존 분석 파이프라인 연동
> 기존 텍스트 입력 경로에 **음성 입력 경로**를 추가하는 확장 모듈

---

## 목차

1. [개요](#1-개요)
2. [아키텍처 확장](#2-아키텍처-확장)
3. [STT 서버 (Whisper FastAPI)](#3-stt-서버-whisper-fastapi)
4. [Node.js STT 연동](#4-nodejs-stt-연동)
5. [한글 후처리 (Preprocess)](#5-한글-후처리-preprocess)
6. [데이터베이스 확장](#6-데이터베이스-확장)
7. [API 엔드포인트](#7-api-엔드포인트)
8. [데이터 흐름](#8-데이터-흐름)
9. [Whisper 모델 비교](#9-whisper-모델-비교)
10. [환경변수](#10-환경변수)
11. [디렉토리 구조](#11-디렉토리-구조)
12. [실행 방법](#12-실행-방법)
13. [테스트 결과](#13-테스트-결과)
14. [향후 개선 방향](#14-향후-개선-방향)

---

## 1. 개요

### 1.1 목적

기존 시스템은 **텍스트 입력만** 지원하여, 119 신고 접수 시 통화 음성을 수동으로 텍스트로 옮겨야 했다.
STT 파이프라인 추가로 **음성 파일을 직접 업로드**하면 자동으로 텍스트 변환 → 기존 NL 파싱 → ML → SOP 파이프라인으로 연결된다.

### 1.2 핵심 기능

| 기능 | 설명 |
|------|------|
| 음성 → 텍스트 변환 | OpenAI Whisper (medium 모델) |
| 청크 단위 STT | 세션 기반으로 음성을 분할 전송/변환 가능 |
| 한글 숫자 정규화 | "사층" → "4층", "십오명" → "15명" 등 |
| 기존 파이프라인 연동 | STT 결과 → analyzeIncident() → CAN Card 생성 |

---

## 2. 아키텍처 확장

### 2.1 기존 3-서버 → 4-서버 구조

```
┌────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│  React 프론트   │────▶│  Node.js Express  │────▶│  FastAPI (Python)    │
│  (Vite :5173)  │◀────│  (Bridge :3000)   │◀────│  (AI Engine :8000)  │
└────────────────┘     └──────────────────┘     └─────────────────────┘
                              │    │                      │
                              │    │                      ├── Ollama LLM (qwen3:8b)
                              │    │                      ├── XGBoost 모델
                              │    ▼                      ├── V-WORLD API
                              │  SQLite DB                ├── 기상청 API
                              │  (인시던트 + STT 청크)     └── 소방용수 CSV
                              │
                              ▼
                       ┌──────────────────┐
                       │  Whisper STT      │  ◀── 신규 추가
                       │  (FastAPI :9000)  │
                       └──────────────────┘
```

### 2.2 서버별 역할 (변경분)

| 서버 | 포트 | 변경 사항 |
|------|------|-----------|
| **React (Vite)** | 5173 | (향후) 녹음 버튼 UI 추가 예정 |
| **Node.js Express** | 3000 | STT 라우트 추가, multer 파일 업로드, preprocess_service 추가 |
| **FastAPI (AI Engine)** | 8000 | 변경 없음 |
| **Whisper STT** | 9000 | **신규** — OpenAI Whisper 기반 음성 인식 서버 |

---

## 3. STT 서버 (Whisper FastAPI)

### 3.1 구성 파일

| 파일 | 역할 |
|------|------|
| `STT/main.py` | FastAPI 앱, 엔드포인트 정의, CORS 설정 |
| `STT/whisper_handler.py` | Whisper 모델 로드/추론 래퍼 (싱글톤) |
| `STT/requirements.txt` | Python 의존성 |
| `STT/run.sh` | 실행 스크립트 |

### 3.2 whisper_handler.py — WhisperHandler 클래스

```python
class WhisperHandler:
    def __init__(self, model="base", device="cpu"):
        self.model = whisper.load_model(model, device=device)

    def transcribe(self, audio_bytes, mime_type="audio/wav", language="ko"):
        # 1. BytesIO로 변환
        # 2. librosa.load(sr=16000, mono=True) → numpy float32
        # 3. whisper.transcribe() 실행
        # 4. { text, language, segments, model, source } 반환
```

- **싱글톤 패턴**: `get_handler()` 함수로 전역 인스턴스 관리
- **모델 재로드**: `reload_handler(model, device)` 또는 `POST /reload` API로 런타임 변경 가능
- **지원 포맷**: wav, mp3, m4a, flac (librosa가 디코딩)

### 3.3 엔드포인트

| 메서드 | 경로 | 입력 | 설명 |
|--------|------|------|------|
| GET | `/health` | - | 헬스 체크 |
| POST | `/api/stt` | JSON (audio_base64) | base64 인코딩 음성 → 텍스트 |
| POST | `/api/stt/upload` | multipart (audio 파일) | 파일 업로드 → 텍스트 |
| POST | `/reload` | query (model, device) | 모델 런타임 재로드 |

### 3.4 `/api/stt` 요청/응답

**요청 (JSON):**
```json
{
    "file_name": "recording.wav",
    "mime_type": "audio/wav",
    "language": "ko",
    "audio_base64": "UklGRiQA..."
}
```

**응답:**
```json
{
    "text": "수원시청에서 불이 났어요",
    "language": "ko",
    "segments": [
        { "start": 0.0, "end": 2.5, "text": "수원시청에서" },
        { "start": 2.5, "end": 4.0, "text": "불이 났어요" }
    ],
    "model": "medium",
    "source": "whisper"
}
```

---

## 4. Node.js STT 연동

### 4.1 stt_service.js

Node.js 백엔드에서 Whisper STT 서버를 호출하는 클라이언트 모듈.

```
stt_service.js
├── transcribeAudio()        ← 메인 진입점 (MOCK 분기 포함)
│   ├── callSttService()     ← 실제 STT 서버 HTTP 호출
│   └── buildMockTranscript()← MOCK 모드용 더미 텍스트
└── extractTranscript()      ← 다양한 응답 형태에서 텍스트 추출
```

- `STT_SERVER_URL` 환경변수로 STT 서버 주소 지정
- `STT_MOCK_ENABLED=true`로 Mock 모드 가능 (STT 서버 없이 테스트)
- 타임아웃: `STT_TIMEOUT_MS` (기본 30초)

### 4.2 index.js — STT 라우트 추가

기존 `/api/incidents` (텍스트 입력)에 더해 3개의 STT 전용 라우트 추가:

| 라우트 | 설명 |
|--------|------|
| `POST /api/stt/sessions` | STT 세션 생성 (incident 레코드 생성, status=STT_IN_PROGRESS) |
| `POST /api/stt/sessions/:id/chunks` | 음성 청크 업로드 → STT → 후처리 → DB 저장, isFinal 시 분석 실행 |
| `POST /api/stt/transcribe-file` | 파일 한 번에 업로드 → STT → 후처리 → 분석 (원샷) |
| `GET /api/incidents/:id/stt` | STT 청크 결과 조회 |

파일 업로드는 `multer` (memoryStorage) 사용.

---

## 5. 한글 후처리 (Preprocess)

### 5.1 preprocess_service.js

Whisper STT 결과에서 한글 숫자를 아라비아 숫자로 변환하는 후처리 모듈.

**변환 규칙:**

| 규칙 | 예시 |
|------|------|
| 순우리말 + 단위 | "한층" → "1층", "다섯명" → "5명" |
| 한자 숫자 + 단위 | "사층" → "4층", "삼동" → "3동" |
| 복합형 | "십사층" → "14층", "십오명" → "15명" |
| 단독 십 | "십거리" → "10거리" |

**지원 단위 (suffixes):**
```
층, 거리, 번지, 동, 호, 호선, 번, 대, 개,
명, 년, 살, 월, 일, 시, 분, 초,
도, 차선, 차, 길
```

### 5.2 LLM 전처리 (선택적)

`LOCAL_LLM_PREPROCESS_URL` 환경변수가 설정되면, 규칙 기반 정규화 전에 LLM을 통한 전처리를 시도한다. 미설정 시 규칙 기반만 적용.

---

## 6. 데이터베이스 확장

### 6.1 stt_chunks 테이블 (신규)

```sql
CREATE TABLE IF NOT EXISTS stt_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL,
    seq INTEGER NOT NULL,
    transcript_text TEXT,
    is_final INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT 'stt_service',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
);
```

### 6.2 추가된 Prepared Statements

| Statement | 설명 |
|-----------|------|
| `insertSttChunk` | STT 청크 결과 삽입 |
| `getSttChunksByIncident` | incident_id별 청크 조회 (seq 순) |
| `updateIncidentTranscript` | STT 완료 후 최종 transcript 업데이트 |

---

## 7. API 엔드포인트

### 7.1 전체 API 목록 (STT 추가분 포함)

#### Whisper STT 서버 (:9000)

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/health` | 헬스 체크 |
| POST | `/api/stt` | JSON base64 음성 → 텍스트 |
| POST | `/api/stt/upload` | 파일 업로드 → 텍스트 |
| POST | `/reload` | 모델 런타임 재로드 |

#### Node.js Express (:3000) — 추가된 라우트

| 메서드 | 경로 | 설명 |
|--------|------|------|
| POST | `/api/stt/sessions` | STT 세션 생성 |
| POST | `/api/stt/sessions/:id/chunks` | 음성 청크 STT + 후처리 (isFinal 시 분석) |
| POST | `/api/stt/transcribe-file` | 원샷 파일 STT + 분석 |
| GET | `/api/incidents/:id/stt` | STT 청크 결과 조회 |

---

## 8. 데이터 흐름

### 8.1 원샷 파일 업로드 플로우

```
사용자: 음성 파일 (wav/mp3) 업로드
  │
  ▼
┌──────────────────────────────────────────────────────────────┐
│  [Node.js] POST /api/stt/transcribe-file                     │
│    1. multer → req.file.buffer (메모리)                       │
│    2. INSERT incidents (status=STT_IN_PROGRESS)               │
│    3. transcribeAudio({ audioBuffer, fileName, mimeType })   │
│       → POST http://127.0.0.1:9000/api/stt                  │
│       → { transcript: "수원시청에서 불이 났어요..." }          │
│    4. callLocalPreprocessLlm({ transcript })                  │
│       → 한글 숫자 정규화 ("사층" → "4층")                     │
│    5. INSERT stt_chunks (seq=1, is_final=1)                   │
│    6. finalizeSttAndAnalyze()                                 │
│       → UPDATE incidents.reporter_text                        │
│       → analyzeIncident() → 기존 파이프라인 실행              │
│    7. 응답: { incidentId, transcript, analysis }              │
└──────────────────────────────────────────────────────────────┘
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  [Whisper STT :9000]                                         │
│    1. base64 디코드 → 바이너리                                │
│    2. librosa.load(sr=16000, mono=True)                       │
│    3. whisper.transcribe(audio, language=None)                │
│    4. → { text, language, segments, model }                  │
└──────────────────────────────────────────────────────────────┘
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  [기존 파이프라인 — 변경 없음]                                │
│    Stage A: 자연어 파싱 (Ollama LLM / 규칙 기반)              │
│    Stage B: ML 추론 (XGBoost)                                │
│    Stage C: SOP LLM 판정                                     │
│    → CAN Card 생성                                           │
└──────────────────────────────────────────────────────────────┘
```

### 8.2 청크 단위 세션 플로우

```
사용자: 녹음 시작
  │
  ▼
POST /api/stt/sessions { address }
  → { incidentId: 42, status: "STT_IN_PROGRESS" }
  │
  ▼ (반복)
POST /api/stt/sessions/42/chunks
  [multipart: audio=chunk1.wav, seq=1, isFinal=false]
  → STT → 후처리 → DB 저장
  → { partialTranscript: "수원시청에서 불이 났어요" }
  │
  ▼ (마지막 청크)
POST /api/stt/sessions/42/chunks
  [multipart: audio=chunk3.wav, seq=3, isFinal=true]
  → STT → 후처리 → DB 저장
  → 전체 transcript 조합 → analyzeIncident() 실행
  → { transcript: "전체 텍스트...", analysis: { canCard, ml, ... } }
```

---

## 9. Whisper 모델 비교

### 9.1 모델별 사양

| 모델 | 파라미터 | VRAM/메모리 | 상대 속도 |
|------|----------|-------------|-----------|
| tiny | 39M | ~1GB | 가장 빠름 |
| base | 74M | ~1GB | 빠름 |
| small | 244M | ~2GB | 보통 |
| **medium** | **769M** | **~5GB** | **느림** |
| large | 1550M | ~10GB | 가장 느림 |

### 9.2 소방 신고 음성 테스트 결과 (동일 테스트 파일)

**테스트 음성 내용:** 수원시청 3층 사무실 화재 신고

| 항목 | base 모델 | medium 모델 |
|------|-----------|-------------|
| "팔달구" | ❌ "8달고" | △ "8달구" (조사 개선) |
| "효원로" | ❌ "효원으로" | ✅ "효원로" |
| "대피 중" | ❌ "대표 중" | ✅ "대피 중" |
| "이에요" | ❌ "이예요" | ✅ "이에요" |
| "안에" | ❌ "안의" | ✅ "안에" |

**결론:** medium 모델이 소방 도메인에서 실사용 가능한 수준의 정확도를 보임. "팔달구"→"8달구" 같은 숫자 변환 오류는 후처리로 보정 가능.

### 9.3 모델 선택 가이드

| 환경 | 권장 모델 | device |
|------|-----------|--------|
| 개발/테스트 (CPU) | medium | cpu |
| 운영 (RTX 5090) | large | cuda |

---

## 10. 환경변수

### 10.1 STT 서버 (`STT/main.py`)

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `STT_PORT` | 9000 | STT 서버 포트 |
| `STT_HOST` | 127.0.0.1 | STT 서버 바인드 주소 |
| `WHISPER_MODEL` | base | Whisper 모델 크기 (tiny/base/small/medium/large) |
| `WHISPER_DEVICE` | cpu | cpu 또는 cuda |

### 10.2 Node.js 백엔드 (`server/.env`)

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `STT_SERVER_URL` | - | Whisper STT 서버 URL (예: `http://127.0.0.1:9000/api/stt`) |
| `STT_TIMEOUT_MS` | 30000 | STT 호출 타임아웃 (ms) |
| `STT_MOCK_ENABLED` | false | Mock 모드 활성화 |
| `LOCAL_LLM_PREPROCESS_URL` | - | 한글 전처리 LLM URL (미설정 시 규칙 기반만 적용) |
| `LOCAL_LLM_TIMEOUT_MS` | 15000 | 전처리 LLM 타임아웃 (ms) |

---

## 11. 디렉토리 구조

```
ai_fire_command_and_control/
├── STT/                              ◀── 신규 추가
│   ├── main.py                       # FastAPI STT 서버 (포트 9000)
│   ├── whisper_handler.py            # Whisper 모델 래퍼
│   ├── requirements.txt              # Python 의존성
│   ├── run.sh                        # 실행 스크립트
│   ├── run.bat                       # Windows 실행 스크립트
│   ├── test_record.html              # STT 테스트 페이지 (파일 업로드)
│   └── data/
│       ├── train_result/             # 학습 결과 CSV
│       └── vocab/                    # 토크나이저/어휘 파일
│
├── server/
│   ├── src/
│   │   ├── index.js                  # Express 서버 (STT 라우트 추가)
│   │   ├── stt_service.js            # ◀── 신규: STT 서버 호출 클라이언트
│   │   ├── preprocess_service.js     # ◀── 신규: 한글 숫자 정규화
│   │   ├── pipeline.js               # 분석 파이프라인 (기존)
│   │   ├── ml_service.js             # ML_setting 호출 (기존)
│   │   ├── db.js                     # SQLite (stt_chunks 테이블 추가)
│   │   └── db-cli.js                 # DB CLI 도구
│   └── package.json                  # multer 의존성 추가
│
├── src/                              # React 프론트엔드 (변경 없음)
└── ...
```

---

## 12. 실행 방법

### 12.1 STT 서버 실행

```bash
# 의존성 설치
pip install openai-whisper librosa python-multipart fastapi uvicorn

# medium 모델로 실행 (첫 실행 시 모델 자동 다운로드 ~1.42GB)
cd ai_fire_command_and_control/STT
WHISPER_MODEL=medium python3 main.py

# GPU 사용 시 (RTX 5090)
WHISPER_MODEL=large WHISPER_DEVICE=cuda python3 main.py
```

### 12.2 Node.js 백엔드 실행

```bash
cd ai_fire_command_and_control/server

# .env 설정
echo 'STT_SERVER_URL=http://127.0.0.1:9000/api/stt' >> .env

npm install   # multer 포함
npm run dev
```

### 12.3 테스트

```bash
# 1. 헬스 체크
curl http://127.0.0.1:9000/health

# 2. 파일 업로드 STT (직접 Whisper 서버)
curl -X POST http://127.0.0.1:9000/api/stt/upload \
  -F "audio=@test.wav" \
  -F "language=ko"

# 3. 웹 테스트 페이지
# http://localhost:8080/test_record.html (STT 디렉토리에서 python3 -m http.server 8080)

# 4. Node.js 경유 원샷 STT + 분석
curl -X POST http://localhost:3000/api/stt/transcribe-file \
  -F "audio=@test.wav" \
  -F "language=ko"
```

---

## 13. 테스트 결과

### 13.1 테스트 환경

| 항목 | 값 |
|------|-----|
| OS | macOS (Darwin 25.3.0, Apple Silicon) |
| Python | 3.13.9 |
| Whisper | openai-whisper 20250625 |
| 모델 | medium (769M params) |
| device | cpu |
| 테스트 일자 | 2026-03-25 |

### 13.2 테스트 시나리오

**입력 음성:** 수원시청 3층 사무실 화재 신고 (119 신고 시뮬레이션)

**medium 모델 STT 결과:**
> 여러분 났어요. 불 났어요. 불이 났어요. 수원시청에서 불이 났어요. 주소요. 경기도 수원시 8달구 효원로 241번지 수원시청이요. 3층 사무실에서 연기가 엄청 나고 있고 불꽃도 보여요. 네, 아직 안에 직원들이 있어요. 대피 중인데 빨리 와주세요. 김수원이요. 제 이름은 김수원이에요. 네, 네. 알겠어요. 엘리베이터 말고 계단으로 내려갈게요. 빨리 와주세요. 제발요. 부탁드립니다.

**평가:**
- 전체 정확도: 실사용 가능 수준
- 주요 오류: "팔달구" → "8달구" (숫자-한글 혼동)
- 소방 도메인 핵심 정보(층수, 연기, 불꽃, 대피, 인원) 정확히 인식

---

## 14. 향후 개선 방향

| 항목 | 설명 | 우선순위 |
|------|------|----------|
| GPU 배포 | RTX 5090에서 large 모델 + CUDA로 정확도/속도 향상 | 높음 |
| 프론트엔드 녹음 UI | IncidentInputPage에 마이크 버튼 추가 (프론트 작업자 담당) | 높음 |
| 후처리 보정 | "8달구"→"팔달구" 등 숫자-한글 역변환, 소방 도메인 사전 | 중간 |
| 실시간 스트리밍 | WebSocket 기반 실시간 STT (현재는 파일 단위) | 낮음 |
| faster-whisper | CTranslate2 기반 최적화 버전으로 교체 시 4~8배 속도 향상 | 중간 |
