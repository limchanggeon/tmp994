#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STT (Speech-to-Text) 모듈
신고 전화 음성을 텍스트로 변환
추후: Whisper, Google Speech-to-Text, Naver Clova 등 통합 가능
"""

import os
import json
from typing import Dict, Any, Optional
from pathlib import Path

# STT 제공자 설정
STT_PROVIDER = os.getenv("STT_PROVIDER", "local_whisper")  # local_whisper, google, naver, aws


class STTProcessor:
    """음성 파일을 텍스트로 변환"""
    
    def __init__(self, provider: str = "local_whisper"):
        self.provider = provider
        self.supported_formats = [".wav", ".mp3", ".m4a", ".flac", ".ogg"]
    
    def process_audio_file(self, audio_path: str) -> Dict[str, Any]:
        """
        음성 파일을 텍스트로 변환
        
        Args:
            audio_path: 음성 파일 경로
        
        Returns:
            {
                "status": "success",
                "text": "여보세요? 지금 불이 났어요...",
                "confidence": 0.95,
                "language": "ko",
                "duration": 12.5,
                "provider": "local_whisper"
            }
        """
        
        audio_path = Path(audio_path)
        if not audio_path.exists():
            return {
                "status": "error",
                "message": f"파일을 찾을 수 없음: {audio_path}"
            }
        
        if audio_path.suffix.lower() not in self.supported_formats:
            return {
                "status": "error",
                "message": f"지원되지 않는 형식: {audio_path.suffix}"
            }
        
        # 제공자별 처리
        if self.provider == "local_whisper":
            return self._process_with_whisper(audio_path)
        elif self.provider == "google":
            return self._process_with_google(audio_path)
        elif self.provider == "naver":
            return self._process_with_naver(audio_path)
        elif self.provider == "aws":
            return self._process_with_aws(audio_path)
        else:
            return {
                "status": "error",
                "message": f"지원되지 않는 제공자: {self.provider}"
            }
    
    def _process_with_whisper(self, audio_path: Path) -> Dict[str, Any]:
        """
        로컬 Whisper 모델 사용 (OpenAI)
        설치: pip install openai-whisper
        """
        try:
            import whisper
            
            print(f"🎙️ Whisper로 처리 중: {audio_path}")
            
            # 모델 로드 (base/small/medium/large)
            model = whisper.load_model("base")
            result = model.transcribe(str(audio_path), language="ko", fp16=False)
            
            return {
                "status": "success",
                "text": result["text"],
                "confidence": result.get("confidence", 0.9),
                "language": "ko",
                "provider": "local_whisper",
                "segments": result.get("segments", [])
            }
        except ImportError:
            return {
                "status": "error",
                "message": "Whisper 설치 필요: pip install openai-whisper",
                "hint": "또는 STT_PROVIDER=google로 변경"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Whisper 처리 실패: {str(e)}"
            }
    
    def _process_with_google(self, audio_path: Path) -> Dict[str, Any]:
        """
        Google Cloud Speech-to-Text API 사용
        설정: GOOGLE_APPLICATION_CREDENTIALS 환경변수 필요
        """
        try:
            from google.cloud import speech_v1
            
            print(f"🎙️ Google Speech-to-Text 처리 중: {audio_path}")
            
            client = speech_v1.SpeechClient()
            
            with open(audio_path, "rb") as audio_file:
                content = audio_file.read()
            
            audio = speech_v1.RecognitionAudio(content=content)
            config = speech_v1.RecognitionConfig(
                encoding=speech_v1.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=16000,
                language_code="ko-KR",
            )
            
            response = client.recognize(config=config, audio=audio)
            
            transcription = ""
            for result in response.results:
                transcription += result.alternatives[0].transcript
            
            return {
                "status": "success",
                "text": transcription,
                "confidence": 0.95,
                "language": "ko-KR",
                "provider": "google"
            }
        except ImportError:
            return {
                "status": "error",
                "message": "Google Cloud 라이브러리 설치 필요: pip install google-cloud-speech"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Google Speech-to-Text 처리 실패: {str(e)}"
            }
    
    def _process_with_naver(self, audio_path: Path) -> Dict[str, Any]:
        """
        Naver Clova Speech Recognition API 사용
        설정: NAVER_CLIENT_ID, NAVER_CLIENT_SECRET 필요
        """
        try:
            import requests
            
            print(f"🎙️ Naver Clova 처리 중: {audio_path}")
            
            client_id = os.getenv("NAVER_CLIENT_ID")
            client_secret = os.getenv("NAVER_CLIENT_SECRET")
            
            if not (client_id and client_secret):
                return {
                    "status": "error",
                    "message": "Naver 인증 정보 필요: NAVER_CLIENT_ID, NAVER_CLIENT_SECRET"
                }
            
            url = "https://naveropenapi.apigw.ntruss.com/recog/v1/stt?lang=Kor"
            
            with open(audio_path, "rb") as f:
                files = {"media": f}
                headers = {
                    "X-NCP-APIGW-API-KEY-ID": client_id,
                    "X-NCP-APIGW-API-KEY": client_secret,
                }
                
                response = requests.post(url, files=files, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "status": "success",
                    "text": result.get("text", ""),
                    "confidence": 0.95,
                    "language": "ko",
                    "provider": "naver"
                }
            else:
                return {
                    "status": "error",
                    "message": f"Naver API 오류: {response.status_code}"
                }
        except ImportError:
            return {
                "status": "error",
                "message": "requests 라이브러리 필요: pip install requests"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Naver Clova 처리 실패: {str(e)}"
            }
    
    def _process_with_aws(self, audio_path: Path) -> Dict[str, Any]:
        """
        AWS Transcribe 사용
        설정: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY 필요
        """
        try:
            import boto3
            
            print(f"🎙️ AWS Transcribe 처리 중: {audio_path}")
            
            client = boto3.client("transcribe")
            
            # S3에 업로드 필요 (또는 로컬 파일 직접 처리)
            job_name = f"fire-incident-{int(__import__('time').time())}"
            
            response = client.start_transcription_job(
                TranscriptionJobName=job_name,
                Media={"MediaFileUri": f"file://{audio_path.absolute()}"},
                MediaFormat=audio_path.suffix.lower().lstrip("."),
                LanguageCode="ko-KR",
            )
            
            # 실시간 완료 대기 (polling)
            while True:
                job = client.get_transcription_job(TranscriptionJobName=job_name)
                if job["TranscriptionJob"]["TranscriptionJobStatus"] in ["COMPLETED", "FAILED"]:
                    break
                __import__('time').sleep(2)
            
            if job["TranscriptionJob"]["TranscriptionJobStatus"] == "COMPLETED":
                return {
                    "status": "success",
                    "text": job["TranscriptionJob"]["Transcript"],
                    "confidence": 0.95,
                    "language": "ko",
                    "provider": "aws"
                }
            else:
                return {
                    "status": "error",
                    "message": "AWS Transcribe 작업 실패"
                }
        except ImportError:
            return {
                "status": "error",
                "message": "AWS SDK 설치 필요: pip install boto3"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"AWS Transcribe 처리 실패: {str(e)}"
            }


def transcribe_audio(audio_path: str, provider: Optional[str] = None) -> Dict[str, Any]:
    """오디오 파일을 텍스트로 변환 (메인 함수)"""
    provider = provider or STT_PROVIDER
    processor = STTProcessor(provider)
    return processor.process_audio_file(audio_path)


if __name__ == "__main__":
    # 테스트 (실제 음성 파일 필요)
    test_audio = "test_call.wav"
    
    if Path(test_audio).exists():
        print(f"🎙️ STT 테스트: {test_audio}")
        result = transcribe_audio(test_audio)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"⚠️ 테스트 파일 없음: {test_audio}")
        print("다음 STT 제공자 지원:")
        print("  - local_whisper (로컬): pip install openai-whisper")
        print("  - google: Google Cloud Speech-to-Text")
        print("  - naver: Naver Clova Speech Recognition")
        print("  - aws: AWS Transcribe")
