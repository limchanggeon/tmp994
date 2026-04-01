# 변경 이력 및 추가 작업 내역

기존 README.md 이후 진행된 통합 작업 기록입니다.

---

## 1. 전체 아키텍처 통합

기존 백엔드 브랜치(STT + DB)를 ML_setting 프로젝트에 통합했습니다.

### 서버 구성 (4개)

| 서버 | 파일 | 포트 | 역할 |
|------|------|------|------|
| ML/LLM 분석 | `app.py` | 8000 | NL 파싱 → XGBoost → SOP 추론 |
| 백엔드 API | `server/main.py` | 3001 | 오디오 업로드 → STT → ML 전달 → DB 저장 |
| STT | `STT/main.py` | 9000 | Whisper 음성 인식 |
| 프론트엔드 | `ai_fire_command_and_control/` | 5173 | React + Vite |

### 실행 방법

```
run.bat
```

모든 서버를 한 번에 기동합니다. ML 서버(8000)는 현재 창에서 포그라운드로 실행됩니다.

---

## 2. run.bat 수정

### 문제
- `npm` 명령어 미인식 (Node.js가 PATH에 없는 Windows 환경)
- 한글 포함 시 인코딩 깨짐

### 해결
- `chcp 65001` 추가로 UTF-8 설정
- `SET PATH=C:\Program Files\nodejs\;%PATH%` 추가
- npm 전체 경로 사용: `"C:\Program Files\nodejs\npm.cmd"`

---

## 3. config/.env 통합

모든 서버가 공용으로 읽는 단일 환경변수 파일로 통합했습니다.

위치: `config/.env`

추가된 항목:

```env
ML_SERVER_URL=http://localhost:8000/api/analyze
STT_SERVER_URL=http://localhost:9000
UPLOAD_DIR=./data/uploads
DB_PATH=./data/app.db
WHISPER_MODEL=large
WHISPER_DEVICE=cuda
```

각 서버(`server/main.py`, `STT/main.py`)에서 시작 시 `config/.env`를 우선 로드하도록 수정:

```python
_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT / "config" / ".env", override=True)
load_dotenv(override=False)  # 로컬 .env fallback
```

---

## 4. app.py — DB 연동 및 엔드포인트 추가

### 4-1. DB 저장 연동

`/api/analyze` 분석 완료 후 SQLite에 자동 저장:

```
incidents → ml_results → can_cards → analysis_logs
```

`server/db.py`를 공유 사용 (`sys.path`에 `server/` 추가):

```python
sys.path.insert(0, str(ROOT / "server"))
from db import db
```

### 4-2. 추가 엔드포인트

| 메서드 | 경로 | 설명 |
|--------|------|------|
| `GET` | `/api/incidents` | 최근 분석 이력 목록 (기본 20건) |
| `GET` | `/api/incidents/{id}` | 특정 분석 상세 조회 |
| `POST` | `/api/transcribe` | 프론트 음성 파일 → STT 서버(9000) 중계 |

### 4-3. /api/transcribe 동작

프론트엔드 `api.js`가 `POST /api/transcribe`로 파일(`field: file`)을 전송하면,
app.py가 STT 서버의 `/api/stt/upload`(`field: audio`)로 중계하여 결과를 반환합니다.

```
프론트(5173) → Vite proxy → app.py(8000)/api/transcribe → STT(9000)/api/stt/upload
```

---

## 5. server/ml_service.py 수정

### 문제
- ML 서버로 보내는 페이로드 필드명 불일치 (`incident_id`, `transcript` → `user_input`)
- 타임아웃 20초로 LLM 추론 시간 초과

### 해결
```python
# 수정 전
{"incident_id": ..., "transcript": ..., "address": ...}

# 수정 후
{"user_input": transcript, "address": address}
```

타임아웃: `20,000ms` → `120,000ms`

---

## 6. V-WORLD 건물 선택 로직 개선

파일: `api/vworld.py`, `services/risk_analyzer.py`

### 문제
좌표 기준 가장 가까운 건물만 선택하면 실제 대상 건물이 아닌 작은 부속 건물(1층/73㎡)이나 인접 아파트가 선택되는 문제 발생.

### 해결
- `_BBOX_OFFSET`: `0.005` → `0.01` (검색 반경 확대)
- `maxFeatures`: `"50"` → `"100"`
- `_pick_nearest` 로직: 거리순 정렬 후 **사소한 건물 스킵**
  - 조건: 지상 1층 이하 **AND** 면적 200m² 미만
  - 첫 번째 비사소 건물 반환

---

## 7. 풍속 버킷 불일치 수정

### 문제
XGBoost 학습 데이터의 풍속 카테고리와 런타임에서 생성하는 문자열이 달라 인코더 에러 발생.

### 학습 데이터 카테고리

```
0~4 m/s / 5~8 m/s / 9~12 m/s / 13~17 m/s / 18 m/s 이상
```

### 수정 파일

- `api/weather.py` — `wind_speed_to_bucket()` 반환값 수정
- `parser/natural_language_parser.py` — `wind_map` 및 기본값 수정
- `sop/sop_llm_inference.py` — `HIGH_WIND_BUCKETS`, `strong_winds`, `extreme_winds` 집합 수정

---

## 8. XGBoost 모델 캐싱

파일: `sop/sop_llm_inference.py`

요청마다 모델 파일을 디스크에서 재로드하는 비효율 해소.

```python
_cached_model = None
_cached_label_encoders = None

def _get_artifacts():
    global _cached_model, _cached_label_encoders
    if _cached_model is not None:
        return _cached_model, _cached_label_encoders
    # 최초 1회만 디스크 로드
    ...
```

---

## 9. PyTorch CUDA 설정 (RTX 5090 / Windows)

### 문제
기본 설치된 PyTorch가 CPU 전용 빌드(`+cpu`)여서 CUDA 사용 불가.

### RTX 5090 요구사항
- Compute Capability: **sm_120** (Blackwell)
- cu126 이하 빌드는 sm_120 미지원 → **cu128 이상 필요**

### 설치 명령

```powershell
venv\Scripts\pip uninstall torch torchaudio -y
venv\Scripts\pip install torch==2.11.0+cu128 torchaudio==2.11.0+cu128 --index-url https://download.pytorch.org/whl/cu128
```

### 확인

```powershell
venv\Scripts\python -c "import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
# True
# NVIDIA GeForce RTX 5090
```

### 환경변수 설정 (`config/.env`)

```env
WHISPER_MODEL=large
WHISPER_DEVICE=cuda
```

---

## 10. 이슈 트러블슈팅 기록

| 현상 | 원인 | 해결 |
|------|------|------|
| STT 502 에러 | app.py에 `/api/transcribe` 없음 | 엔드포인트 추가 |
| npm not found | Node.js PATH 미등록 | run.bat에 PATH 추가 |
| CUDA not available | PyTorch CPU 빌드 설치됨 | cu128 빌드 재설치 |
| Whisper CPU 경고 | `WHISPER_DEVICE=cpu`로 저장됨 | config/.env 수정 후 서버 재시작 |
| ML 저장 안 됨 | payload 필드명 불일치 | `user_input` 으로 통일 |
| 건물 오인식 | 거리순만 고려, 1층 부속건물 선택 | trivial 건물 스킵 로직 추가 |
| 풍속 인코더 에러 | 카테고리 문자열 불일치 | 학습 데이터 기준으로 통일 |
