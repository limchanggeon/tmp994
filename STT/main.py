"""FastAPI 기반 OpenAI Whisper STT 서버"""

import logging
import os
from typing import Optional
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Query, Request
from fastapi.responses import JSONResponse
import base64
from pydantic import BaseModel
from pathlib import Path
from dotenv import load_dotenv

# 프로젝트 루트의 config/.env 우선 로딩
_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT / "config" / ".env", override=True)
load_dotenv(override=False)  # 로컬 .env fallback

from whisper_handler import get_handler, reload_handler

# ──────────────────────────────────────────────────
# 로깅 설정
# ──────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────
# FastAPI 앱 생성
# ──────────────────────────────────────────────────
app = FastAPI(
    title="Whisper STT Server",
    description="OpenAI Whisper 기반 음성 인식 API",
    version="1.0.0"
)

# ──────────────────────────────────────────────────
# 요청 모델
# ──────────────────────────────────────────────────
class TranscribeRequest(BaseModel):
    """JSON 기반 STT 변환 요청"""
    file_name: str = "audio.wav"
    mime_type: str = "audio/wav"
    language: str = "ko"
    audio_base64: str

# ──────────────────────────────────────────────────
# 엔드포인트
# ──────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health():
    """헬스 체크"""
    return {"status": "ok", "service": "whisper-stt"}

@app.post("/api/stt", tags=["STT"])
async def transcribe(request: Request):
    """
    JSON 또는 Form 기반 STT 변환
    
    JSON 형식:
    ```json
    {
        "file_name": "audio.wav",
        "mime_type": "audio/wav",
        "language": "ko",
        "audio_base64": "..."
    }
    ```
    
    또는 Form 형식:
    - file_name: 파일 이름
    - mime_type: 'audio/wav' 또는 'audio/mp3'
    - language: 언어코드 ('ko', 'en', 'ja', 등)
    - audio_base64: base64 인코딩된 음성
    """
    try:
        content_type = request.headers.get("content-type", "")
        
        # JSON 형식 처리
        if "application/json" in content_type:
            body = await request.json()
            file_name = body.get("file_name", "audio.wav")
            mime_type = body.get("mime_type", "audio/wav")
            language = body.get("language", "ko")
            audio_base64 = body.get("audio_base64", "")
        # Form 형식 처리
        else:
            form = await request.form()
            file_name = form.get("file_name", "audio.wav")
            mime_type = form.get("mime_type", "audio/wav")
            language = form.get("language", "ko")
            audio_base64 = form.get("audio_base64", "")
        
        if not audio_base64:
            raise ValueError("audio_base64를 찾을 수 없습니다.")
        
        # base64 → 바이너리
        audio_bytes = base64.b64decode(audio_base64)
        
        # STT 변환
        handler = get_handler(
            model=os.getenv("WHISPER_MODEL", "large"),
            device=os.getenv("WHISPER_DEVICE", "cpu")
        )
        result = handler.transcribe(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            language=language
        )
        
        logger.info(f"STT 변환 성공: {file_name} -> {len(result['text'])} 글자")
        return result
    
    except Exception as e:
        logger.error(f"STT 변환 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/stt/upload", tags=["STT"])
async def transcribe_file(
    audio: UploadFile = File(...),
    language: str = Form("ko")
):
    """
    파일 업로드 기반 STT 변환 (multipart/form-data)
    
    폼 필드:
    - audio: mp3/wav 파일
    - language: 언어코드 (기본 ko)
    
    응답:
    ```json
    {
        "text": "변환된 텍스트",
        "language": "ko",
        "segments": [...],
        "model": "base",
        "source": "whisper",
        "file_name": "audio.wav"
    }
    ```
    """
    try:
        # 파일 읽기
        content = await audio.read()
        if not content:
            raise ValueError("파일이 비어있습니다.")
        
        # STT 변환
        handler = get_handler(
            model=os.getenv("WHISPER_MODEL", "large"),
            device=os.getenv("WHISPER_DEVICE", "cpu")
        )
        result = handler.transcribe(
            audio_bytes=content,
            mime_type=audio.content_type or "audio/wav",
            language=language
        )
        result["file_name"] = audio.filename
        
        logger.info(f"STT 변환 성공: {audio.filename} -> {len(result['text'])} 글자")
        return result
    
    except Exception as e:
        logger.error(f"파일 STT 변환 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/reload", tags=["Admin"])
async def reload_model(
    model: str = Query("base", description="Whisper 모델 크기 (tiny, base, small, medium, large)"),
    device: str = Query("cuda", description="CPU 또는 CUDA")
):
    """
    모델 재로드 (테스트/디버깅용)
    
    파라미터:
    - model: 'tiny', 'base', 'small', 'medium', 'large'
    - device: 'cpu' 또는 'cuda'
    """
    try:
        reload_handler(model=model, device=device)
        logger.info(f"모델 재로드 완료: {model} ({device})")
        return {"status": "ok", "message": f"Model reloaded: {model} on {device}"}
    except Exception as e:
        logger.error(f"모델 재로드 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ──────────────────────────────────────────────────
# 실행
# ──────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("STT_PORT", 9000))
    host = os.getenv("STT_HOST", "127.0.0.1")
    model = os.getenv("WHISPER_MODEL", "large")
    device = os.getenv("WHISPER_DEVICE", "cuda")
    
    logger.info(f"STT 서버 시작: http://{host}:{port}")
    logger.info(f"Whisper 모델: {model} (device={device})")
    logger.info("Swagger UI: http://localhost:9000/docs")
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )
