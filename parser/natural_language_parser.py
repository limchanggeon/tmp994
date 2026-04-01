#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
자연어 신고 입력 파서
사용자의 음성/텍스트 신고 (예: "여보세요? 지금 불이 났어요, 3명있는데 갑자기 연기가 나요")
를 구조화된 인시던트 데이터로 변환
"""

import json
import re
from typing import Dict, Any, List, Tuple
import os
from pathlib import Path

# LLM 파서 설정
try:
    import ollama
    HAS_OLLAMA = True
except Exception:
    HAS_OLLAMA = False


class NaturalLanguageIncidentParser:
    """자연어 신고를 인시던트 데이터로 변환"""
    
    def __init__(self):
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = os.getenv("OLLAMA_MODEL", "qwen3:8b")

    def _call_local_llm(self, system_prompt: str, user_message: str) -> str | None:
        """로컬 Ollama LLM 호출. 실패 시 None 반환."""
        if HAS_OLLAMA:
            try:
                response = ollama.chat(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                    options={"temperature": 0.1},
                )
                return response["message"]["content"]
            except Exception:
                pass

        # ollama 패키지 없거나 실패 시 HTTP 직접 호출
        try:
            import urllib.request
            payload = json.dumps({
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "stream": False,
                "options": {"temperature": 0.1},
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{self.base_url}/api/chat",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["message"]["content"]
        except Exception:
            return None

    def parse_natural_language(self, user_input: str) -> Dict[str, Any]:
        """
        자연어 입력을 구조화된 인시던트 정보로 변환
        
        Args:
            user_input: 사용자 신고 텍스트
            예: "여보세요? 지금 불이 났어요, 3명있는데 갑자기 연기가 나요"
        
        Returns:
            {
                "confidence": 0.85,
                "incident_data": {
                    "location": "아파트/건물",
                    "fire_detected": true,
                    "person_count": 3,
                    "smoke_level": "heavy",
                    "building_type": "residential",
                    "floors": 5,
                    ...
                },
                "extraction_notes": ["..."],
                "warnings": ["..."]
            }
        """
        
        system_prompt = """당신은 소방 신고 상황을 분석하는 AI입니다.
사용자의 자연어 신고를 다음 JSON 구조로 변환하세요.
(없는 정보는 null 또는 기본값 사용)

구조:
{
  "location_description": "장소 설명",
  "address": "신고 텍스트에서 언급된 장소명 또는 주소를 원문 그대로 추출. 추측하거나 새로 생성 금지. 없으면 null. (예: '수원역', '강남구청', '판교로 242')",
  "fire_detected": true/false,
  "fire_scale": "small/medium/large/unknown",
  "person_count": 정수 또는 null,
  "person_trapped": true/false/unknown,
  "injuries": true/false/unknown,
  "smoke_level": "none/light/medium/heavy/unknown",
  "flame_visible": true/false/unknown,
  "explosion": true/false,
  "building_type": "residential/commercial/industrial/parking/other/unknown",
  "building_structure": "목조/철근콘크리트조/철골조/샌드위치패널조/컨테이너조/기타/unknown",
  "estimated_floors": 정수 또는 null,
  "estimated_underground_floors": 정수 또는 null,
  "estimated_area_m2": 정수 또는 null,
  "hazmat_suspected": true/false/unknown,
  "fire_type": "건축,구조물/자동차,철도차량/임야/기타",
  "facility_category": "주거/산업시설/교육시설/의료시설/판매시설/공공시설/생활서비스/기타",
  "facility_detail": "단독주택/공동주택/공장/음식점/창고/기타",
  "ignition_source": "작동기기/담뱃불, 라이터불/불꽃, 불티/방화/기타/미상",
  "ignition_material": "전기/유류/가스/기타/미상",
  "multi_use_building": true/false,
  "time_description": "시간 설명 (예: 새벽, 점심 등)",
  "wind_condition": "calm/light/strong/unknown",
  "extraction_confidence": 0.0~1.0,
  "key_phrases": ["..."],
  "warnings": ["..."]
}

반드시 JSON만 반환하세요. 설명 금지."""
        
        user_message = f"""이 신고 내용을 분석하고 JSON으로 변환:

"{user_input}"

JSON만 반환하세요."""
        
        # [1] 로컬 LLM 호출 시도
        llm_response = self._call_local_llm(system_prompt, user_message)
        if llm_response:
            try:
                # thinking model의 <thought>...</thought> 태그 제거
                import re as _re
                text = _re.sub(r"<thought>.*?</thought>", "", llm_response, flags=_re.DOTALL).strip()
                # JSON 블록 추출 (마크다운 코드블록 대응)
                if "```" in text:
                    text = text.split("```")[1]
                    if text.startswith("json"):
                        text = text[4:]
                # 중괄호 기준으로 JSON 블록만 추출
                start = text.find("{")
                end = text.rfind("}") + 1
                if start != -1 and end > start:
                    text = text[start:end]
                parsed = json.loads(text.strip())
                incident_data = self._convert_to_incident_format(parsed)
                warnings = parsed.get("warnings", [])
                notes = parsed.get("key_phrases", [])
                confidence = float(parsed.get("extraction_confidence", 0.8))
                address = parsed.get("address") or self._extract_address(user_input)
                return {
                    "status": "success",
                    "confidence": confidence,
                    "incident_data": incident_data,
                    "extraction_notes": notes,
                    "warnings": warnings,
                    "raw_input": user_input,
                    "source": "local_llm",
                    "extracted_address": address,
                }
            except Exception:
                pass  # LLM 응답 파싱 실패 시 rule-based fallback

        # [2] 규칙 기반 fallback
        return self._rule_based_parse(user_input)
    
    def _convert_to_incident_format(self, parsed: Dict) -> Dict[str, Any]:
        """파싱된 데이터를 ML 모델용 포맷으로 변환 (33피처 대응)"""

        # 건물 구조
        structure_map = {
            "목조": "목조", "rc": "철근콘크리트조", "콘크리트": "철근콘크리트조",
            "철근": "철근콘크리트조", "steel": "철골조", "철골": "철골조",
            "샌드위치": "샌드위치패널조", "컨테이너": "컨테이너조",
        }
        structure_input = str(parsed.get("building_structure", "")).lower()
        building_structure = "철근콘크리트조"
        for key, val in structure_map.items():
            if key in structure_input:
                building_structure = val
                break

        # 풍속 — 학습 데이터 카테고리: 0~4 m/s / 5~8 m/s / 9~12 m/s / 13~17 m/s / 18 m/s 이상
        wind_map = {"calm": "0~4 m/s", "light": "5~8 m/s",
                     "strong": "9~12 m/s", "unknown": "5~8 m/s"}
        wind = wind_map.get(parsed.get("wind_condition", "unknown"), "5~8 m/s")

        # 건물 유형별 기본값
        building_type = parsed.get("building_type", "unknown")
        floors = parsed.get("estimated_floors") or 5
        underground = parsed.get("estimated_underground_floors") or 0
        area = parsed.get("estimated_area_m2") or 1000

        type_defaults = {
            "residential": (10, 5000), "commercial": (15, 8000),
            "industrial": (3, 10000), "parking": (3, 2000),
        }
        for t, (df, da) in type_defaults.items():
            if t in str(building_type):
                floors = floors if floors != 5 else df
                area = area if area != 1000 else da
                break

        # 화재유형
        fire_type_map = {
            "industrial": "건축,구조물", "residential": "건축,구조물",
            "commercial": "건축,구조물", "parking": "자동차,철도차량",
        }
        fire_type = parsed.get("fire_type", "건축,구조물")
        if fire_type in (None, "건축,구조물"):
            fire_type = fire_type_map.get(str(building_type), "건축,구조물")

        # 시설장소 대분류
        facility_map = {
            "residential": "주거", "industrial": "산업시설",
            "commercial": "생활서비스", "parking": "자동차,철도차량",
        }
        facility_cat = parsed.get("facility_category", "미상")
        if facility_cat in (None, "미상", "기타"):
            facility_cat = facility_map.get(str(building_type), "기타")

        # 시설장소 중분류
        facility_detail = parsed.get("facility_detail", "미상")
        if facility_detail in (None, "미상", "기타"):
            detail_map = {"residential": "공동주택", "industrial": "공장",
                          "commercial": "음식점", "parking": "자동차"}
            facility_detail = detail_map.get(str(building_type), "기타")

        # 발화열원·물질
        ignition_src = parsed.get("ignition_source", "미상(발화원인)")
        if ignition_src in (None, "기타"):
            ignition_src = "미상(발화원인)"
        ignition_mat = parsed.get("ignition_material", "미상")
        if ignition_mat in (None, "기타"):
            ignition_mat = "미상"

        # 다중이용업소
        mub = "Y" if parsed.get("multi_use_building") else "N"

        # 요일/시간
        from datetime import datetime
        now = datetime.now()
        days = ["월", "화", "수", "목", "금", "토", "일"]
        dow = days[now.weekday()]
        hour = now.hour

        return {
            "BLDG_STRCTR_NM": building_structure,
            "GRND_NOFL": int(floors),
            "UDGD_NOFL": int(underground),
            "BLDG_GFA": int(area),
            "BTTM_AREA": int(area * 0.3) if area else 0,
            "HR_UNIT_WSPD_INFO": wind,
            "HR_UNIT_HUM": 50,
            "HR_UNIT_ARTMP": 15,
            "FIRE_MONTH": now.month,
            "FIRE_HOUR": hour,
            "DOW_NM": dow,
            "FIRE_TYPE_NM": fire_type,
            "FCLT_PLC_LCLSF_NM": facility_cat,
            "FCLT_PLC_MCLSF_NM": facility_detail,
            "IGTN_HTSRC_NM": ignition_src,
            "IGTN_DMNT_LCLSF_NM": ignition_mat,
            "MUB_YN": mub,
            "FIRE_INSRNC_OBLG_TRGT_YN": "N",
            "ARSON_MNG_TRGT_YN": "N",
        }
    
    def _rule_based_parse(self, user_input: str) -> Dict[str, Any]:
        """
        간단한 규칙 기반 파싱 (LLM 실패시 폴백)
        """
        
        from datetime import datetime
        now = datetime.now()
        days = ["월", "화", "수", "목", "금", "토", "일"]

        incident_data = {
            "BLDG_STRCTR_NM": "철근콘크리트조",
            "GRND_NOFL": 5,
            "UDGD_NOFL": 0,
            "BLDG_GFA": 1000,
            "BTTM_AREA": 300,
            "HR_UNIT_WSPD_INFO": "5~8 m/s",
            "HR_UNIT_HUM": 50,
            "HR_UNIT_ARTMP": 15,
            "FIRE_MONTH": now.month,
            "FIRE_HOUR": now.hour,
            "DOW_NM": days[now.weekday()],
            "FIRE_TYPE_NM": "건축,구조물",
            "FCLT_PLC_LCLSF_NM": "기타",
            "FCLT_PLC_MCLSF_NM": "기타",
            "IGTN_HTSRC_NM": "미상(발화원인)",
            "IGTN_DMNT_LCLSF_NM": "미상",
            "MUB_YN": "N",
            "FIRE_INSRNC_OBLG_TRGT_YN": "N",
            "ARSON_MNG_TRGT_YN": "N",
        }
        
        warnings = []
        notes = []
        
        # 주소 추출 (규칙 기반)
        extracted_address = self._extract_address(user_input)

        # 패턴 매칭
        text = user_input.lower()
        
        # 건물 유형 + 새 피처 매핑
        if "아파트" in text or "주택" in text:
            incident_data["BLDG_STRCTR_NM"] = "철근콘크리트조"
            incident_data["FCLT_PLC_LCLSF_NM"] = "주거"
            incident_data["FCLT_PLC_MCLSF_NM"] = "공동주택" if "아파트" in text else "단독주택"
            incident_data["GRND_NOFL"] = 15 if "아파트" in text else 3
            incident_data["BLDG_GFA"] = 5000 if "아파트" in text else 200
            notes.append("주거용 건물 감지")
        elif "공장" in text or "산업" in text or "창고" in text:
            incident_data["BLDG_STRCTR_NM"] = "철골조"
            incident_data["FCLT_PLC_LCLSF_NM"] = "산업시설"
            incident_data["FCLT_PLC_MCLSF_NM"] = "공장"
            incident_data["BLDG_GFA"] = 10000
            notes.append("산업 시설 감지")
        elif "상점" in text or "건물" in text or "음식점" in text:
            incident_data["BLDG_STRCTR_NM"] = "철근콘크리트조"
            incident_data["FCLT_PLC_LCLSF_NM"] = "생활서비스"
            incident_data["FCLT_PLC_MCLSF_NM"] = "음식점" if "음식점" in text else "기타"
            notes.append("상업용 건물 감지")

        # 화학물질/위험물
        if "화학" in text or "위험물" in text or "유류" in text:
            incident_data["IGTN_DMNT_LCLSF_NM"] = "유류" if "유류" in text else "기타"
            warnings.append("위험물질 의심 — 특수대 투입 고려")

        # 폭발
        if "폭발" in text:
            incident_data["FIRE_TYPE_NM"] = "건축,구조물"
            warnings.append("폭발 발생 — 추가 폭발 위험 경고")

        # 강풍
        if "강풍" in text or "바람" in text:
            incident_data["HR_UNIT_WSPD_INFO"] = "13~17 m/s"
            notes.append("강풍 감지")

        # 야간
        if "야간" in text or "밤" in text or "새벽" in text:
            incident_data["FIRE_HOUR"] = 2 if "새벽" in text else 23
            notes.append("야간 시간대 감지")
        
        # 인원 추출
        person_match = re.search(r'(\d+).*?명', text)
        if person_match:
            person_count = int(person_match.group(1))
            if person_count > 10:
                warnings.append(f"다수 인원({person_count}명) 탇보 - 긴급 출동 필요")
        
        # 연기 정도
        if "흙연기" in text or "많은 연기" in text or "농연" in text:
            notes.append("농연(heavy smoke) 감지")
        elif "연기" in text:
            notes.append("연기 감지")
        
        # 화염
        if "불" in text or "화염" in text or "타고" in text:
            notes.append("화염 감지")
        
        return {
            "status": "rule_based",
            "confidence": 0.6,
            "incident_data": incident_data,
            "extraction_notes": notes,
            "warnings": warnings,
            "raw_input": user_input,
            "extracted_address": extracted_address,
        }


    def _extract_address(self, text: str) -> str | None:
        """텍스트에서 한국 주소 패턴 추출 (규칙 기반)."""
        SIDO = r'(?:서울|부산|대구|인천|광주|대전|울산|세종|경기|강원|충북|충남|전북|전남|경북|경남|제주)'
        SIDO_SUFFIX = r'(?:특별시|광역시|특별자치시|도|특별자치도)?'

        # 도로명 주소: SIDO ~로/길 숫자
        road = re.search(
            SIDO + SIDO_SUFFIX
            + r'\s*\S+(?:시|군|구)\s*(?:\S+구\s+)?'
            + r'\S+(?:로|길)\s*\d+(?:-\d+)?',
            text,
        )
        if road:
            return road.group(0).strip()

        # SIDO 없이 도로명: ~시/군/구 ~로/길 숫자
        road2 = re.search(
            r'(\S+(?:시|군|구)\s+(?:\S+구\s+)?\S+(?:로|길)\s*\d+(?:-\d+)?)',
            text,
        )
        if road2:
            return road2.group(1).strip()

        # 지번 주소: SIDO ~동/리 + optional 지번 (숫자+층 제외)
        jibun = re.search(
            SIDO + SIDO_SUFFIX
            + r'\s*\S+(?:시|군|구)\s*(?:\S+구\s+)?'
            + r'\S+(?:동|리|읍|면)(?:\s+(\d+(?:-\d+)?))?',
            text,
        )
        if jibun:
            addr = jibun.group(0).strip()
            if jibun.group(1):
                after = text[jibun.end():]
                if re.match(r'\s*층', after):
                    addr = text[jibun.start():jibun.start() + jibun.group(0).index(jibun.group(1))].strip()
            return addr

        # 간단 패턴: ~구 ~동 + optional 지번 (숫자+층 제외)
        simple = re.search(
            r'(\S+(?:시|군|구)\s+\S+(?:동|리|읍|면))(\s+(\d+(?:-\d+)?))?',
            text,
        )
        if simple:
            addr = simple.group(1)
            if simple.group(3):
                after = text[simple.end():]
                if not re.match(r'\s*층', after):
                    addr += simple.group(2)
            return addr.strip()

        # 랜드마크/건물명 패턴: ~시청, ~역, ~대학교, ~병원, ~공항 등
        landmark = re.search(
            r'(' + SIDO + SIDO_SUFFIX
            + r'\s*\S*(?:시청|도청|구청|군청|역|대학교?|병원|공항|터미널|시장|경찰서|소방서|학교|센터|타워|빌딩|마트))',
            text,
        )
        if landmark:
            return landmark.group(1).strip()

        # SIDO 없이 ~시청/역 등
        landmark2 = re.search(
            r'(\S+(?:시청|도청|구청|군청|역|대학교?|병원|공항|터미널|시장|경찰서|소방서|학교|센터|타워|빌딩|마트))',
            text,
        )
        if landmark2:
            return landmark2.group(1).strip()

        return None


def parse_incident_report(user_input: str) -> Dict[str, Any]:
    """신고 입력 파싱 메인 함수"""
    parser = NaturalLanguageIncidentParser()
    return parser.parse_natural_language(user_input)


if __name__ == "__main__":
    # 테스트
    test_inputs = [
        "여보세요? 지금 불이 났어요, 3명있는데 갑자기 연기가 나요",
        "아파트 지하에서 불이 크게 타고있어요. 주민들이 대피중이에요",
        "상가건물 2층에서 화재 신고합니다. 연기가 엄청 많아요",
    ]
    
    for test_input in test_inputs:
        print(f"\n📱 입력: {test_input}")
        result = parse_incident_report(test_input)
        print(f"✅ 결과:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
