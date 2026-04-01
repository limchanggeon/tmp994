"""OpenAI Whisper 래핑 모듈: 한국어 음성 인식"""

import logging
import io
from typing import Optional, Dict, Any
import whisper
import librosa
import numpy as np

logger = logging.getLogger(__name__)

class WhisperHandler:
    """OpenAI Whisper 모델을 다루는 핸들러"""
    
    def __init__(self, model: str = "large", device: str = "cuda"):
        """
        Args:
            model: whisper 모델 크기 ('tiny', 'base', 'small', 'medium', 'large')
            device: 'cpu' 또는 'cuda'
        """
        self.model_name = model
        self.device = device
        self.model = None
        self.is_loaded = False
        self._load_model()
    
    def _load_model(self):
        """Whisper 모델 로드 (첫 호출 시)"""
        try:
            logger.info(f"Whisper 모델 로드 중: {self.model_name} (device={self.device})")
            self.model = whisper.load_model(self.model_name, device=self.device)
            self.is_loaded = True
            logger.info(f"Whisper 모델 로드 완료")
        except Exception as e:
            logger.error(f"Whisper 모델 로드 실패: {e}")
            self.is_loaded = False
            raise
    
    def transcribe(
        self, 
        audio_bytes: bytes, 
        mime_type: str = "audio/wav",
        language: str = "ko"
    ) -> Dict[str, Any]:
        """
        음성 파일을 텍스트로 변환
        
        Args:
            audio_bytes: 음성 파일 바이너리
            mime_type: 'audio/wav' 또는 'audio/mp3'
            language: 언어코드 ('ko', 'en', 등)
        
        Returns:
            {
                "text": "변환된 텍스트",
                "language": "ko",
                "segments": [...],
                "model": "large"
            }
        """
        if not self.is_loaded:
            raise RuntimeError("Whisper 모델이 로드되지 않았습니다.")
        
        try:
            # BytesIO 생성
            audio_io = io.BytesIO(audio_bytes)
            
            # librosa로 음성 로드 (16kHz, mono)
            y, sr = librosa.load(audio_io, sr=16000, mono=True)
            
            # numpy 배열을 float32로 변환
            y = y.astype(np.float32)
            
            # Whisper 변환 (자동 언어 감지 또는 지정)
            result = self.model.transcribe(
                y,
                language=language if language != "ko" else None,  # None이면 자동 감지
                verbose=False
            )
            
            return {
                "text": result.get("text", "").strip(),
                "language": result.get("language", language),
                "segments": result.get("segments", []),
                "model": self.model_name,
                "source": "whisper"
            }
        
        except Exception as e:
            logger.error(f"STT 변환 실패: {e}")
            raise RuntimeError(f"STT 변환 오류: {str(e)}")

# 글로벌 핸들러 인스턴스
_handler: Optional[WhisperHandler] = None

def get_handler(model: str = "large", device: str = "cuda") -> WhisperHandler:
    """싱글톤 핸들러 반환"""
    global _handler
    if _handler is None:
        _handler = WhisperHandler(model=model, device=device)
    return _handler

def reload_handler(model: str = "large", device: str = "cuda"):
    """핸들러 재로드"""
    global _handler
    _handler = WhisperHandler(model=model, device=device)
