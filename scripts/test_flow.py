#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
from sop_llm_inference import run_inference

# 테스트 시나리오들
scenarios = [
    {
        "name": "저위험 - 소규모 화재",
        "data": {
            "BLDG_STRCTR_NM": "목조",
            "GRND_NOFL": 2,
            "BLDG_GFA": 300,
            "HR_UNIT_WSPD_INFO": "1~3 m/s",
            "HR_UNIT_HUM": 70,
            "FIRE_MONTH": 7,
            "FIRE_HOUR": 14,
            "DOW_NM": "월",
        },
    },
    {
        "name": "중위험 - 고층건물",
        "data": {
            "BLDG_STRCTR_NM": "철근콘크리트조",
            "GRND_NOFL": 15,
            "BLDG_GFA": 5000,
            "HR_UNIT_WSPD_INFO": "5~7 m/s",
            "HR_UNIT_HUM": 45,
            "FIRE_MONTH": 3,
            "FIRE_HOUR": 14,
            "DOW_NM": "목",
        },
    },
    {
        "name": "고위험 - 초고층+강풍",
        "data": {
            "BLDG_STRCTR_NM": "철근콘크리트조",
            "GRND_NOFL": 35,
            "BLDG_GFA": 15000,
            "HR_UNIT_WSPD_INFO": "12 m/s 이상",
            "HR_UNIT_HUM": 25,
            "FIRE_MONTH": 1,
            "FIRE_HOUR": 2,
            "DOW_NM": "금",
        },
    },
]

print("=" * 80)
print("🔥 소방 재난대응 SOP AI 엔진 흐름 검증")
print("=" * 80)

for scenario in scenarios:
    print(f"\n📍 시나리오: {scenario['name']}")
    print("-" * 80)

    result = run_inference(scenario["data"])

    # 흐름 표시
    print(f"\n✓ [1단계] 신고 접수")
    print(
        f"  구조: {scenario['data']['BLDG_STRCTR_NM']}, 층수: {scenario['data']['GRND_NOFL']}층"
    )

    print(f"\n✓ [2단계] ML 처리 (XGBoost 예측)")
    ml = result["ml"]
    print(f"  위험도: {ml['risk_probability']:.1%}")
    print(f"  위험 레이블: {'🔴 고위험' if ml['risk_label'] else '🟢 저위험'}")

    print(f"\n✓ [3단계] SOP 규칙 적용")
    sop = result["sop"]
    print(f"  적용 규칙: {', '.join(sop.get('applied_rules', []))}")

    print(f"\n✓ [4단계] LLM (Ollama gpt-oss:20b) 대응단계 판정")
    print(f"  대응단계: {sop['response_stage']}단계 ({sop['stage_kr']})")
    print(f"  판정 사유: {sop['reason']}")

    print(f"\n✓ [5단계] 지휘관 인계")
    print(f"  지휘권한: {sop['command_level']}")
    print(f"  필요자원: {sop['resources']}")
    print(f"  SOP 참조: {', '.join(sop['sop_reference'])}")
    print(f"  조치사항:")
    for i, action in enumerate(sop["required_actions"], 1):
        print(f"    {i}. {action}")

print("\n" + "=" * 80)
print("✅ 흐름 검증 완료")
print("=" * 80)
