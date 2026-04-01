"""
STT 서비스 클라이언트 모듈 (FastAPI STT 서버와의 통신)
"""
import httpx
import os

async def transcribe_audio(
    audio_buffer: bytes,
    file_name: str,
    mime_type: str = "audio/wav",
    language: str = "ko"
) -> dict:
    """
    STT 서버에 오디오를 전송하여 텍스트 변환
    
    Args:
        audio_buffer: 오디오 파일 바이너리
        file_name: 오디오 파일명
        mime_type: MIME 타입 (기본값: audio/wav)
        language: 언어 코드 (기본값: ko)
    
    Returns:
        {'transcript': '...'} 형태의 딕셔너리
    """
    stt_server_url = os.getenv("STT_SERVER_URL", "http://localhost:9000")
    stt_timeout_ms = int(os.getenv("STT_TIMEOUT_MS", "30000"))
    timeout_sec = stt_timeout_ms / 1000.0
    base_url = stt_server_url.rstrip("/")
    upload_url = f"{base_url}/upload" if base_url.endswith("/api/stt") else f"{base_url}/api/stt/upload"

    try:
        async with httpx.AsyncClient(timeout=timeout_sec) as client:
            files = {
                "audio": (file_name, audio_buffer, mime_type)
            }
            data = {
                "language": language
            }
            
            response = await client.post(
                upload_url,
                files=files,
                data=data
            )
            
            if response.status_code != 200:
                raise Exception(f"STT 서버 오류: {response.status_code}")
            
            payload = response.json()
            # STT 서버는 "text" 키로 응답함 (Whisper 표준 응답)
            text = payload.get("text") or payload.get("transcript")
            if not text:
                raise Exception("STT 서버 응답이 비어있거나 잘못됨")
            
            return {
                "transcript": text,
                "language": language,
                "confidence": payload.get("confidence")
            }
    
    except httpx.TimeoutException:
        raise Exception(f"STT 서버 타임아웃 ({stt_timeout_ms}ms)")
    except Exception as e:
        raise Exception(f"STT 변환 실패: {str(e)}")
