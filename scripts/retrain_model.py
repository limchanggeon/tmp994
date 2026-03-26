#!/usr/bin/env python3
"""XGBoost 화재 위험도 모델 — 피처 확장 재학습

원본 60개 컬럼에서 핵심 피처를 최대한 활용하여 재학습.
기존: 8개 피처 → 확장: 기본 18개 + 파생 14개 = 32개 피처

RISK_LABEL 재정의:
  HIGH(1) = 사망>0 OR 부상>=2 OR 재산피해>=1000만원
  LOW(0) = 나머지
"""

import csv
import os
import pickle
import sys
from pathlib import Path
from collections import Counter

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, roc_auc_score
import xgboost as xgb

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
MODEL_DIR = PROJECT_DIR / "models"

# ── 원본 CSV 파일 경로 ──
RAW_FILES = [
    DATA_DIR / "전국 화재 현황\\화재 현황_2019_전국\\화재 현황_2019_전국.csv",
    DATA_DIR / "전국 화재 현황\\화재 현황_2020_전국\\화재 현황_2020_전국.csv",
    DATA_DIR / "전국 화재 현황\\화재 현황_2021_전국\\화재 현황_2021_전국.csv",
    DATA_DIR / "전국 화재 현황\\화재 현황_2022_전국\\화재 현황_2022_전국.csv",
    DATA_DIR / "화재 현황_2023_전국.csv",
]

# ── 피처 정의 ──

# 범주형 피처 (LabelEncoder 적용)
CAT_FEATURES = [
    "BLDG_STRCTR_NM",       # 건물구조
    "HR_UNIT_WSPD_INFO",    # 풍속
    "DOW_NM",               # 요일
    "FIRE_TYPE_NM",         # 화재유형 (건축/임야/차량 등)
    "FCLT_PLC_LCLSF_NM",   # 시설장소 대분류 (주거/산업/교육 등)
    "FCLT_PLC_MCLSF_NM",   # 시설장소 중분류
    "IGTN_HTSRC_NM",       # 발화열원
    "IGTN_DMNT_LCLSF_NM",  # 발화물질 대분류
]

# 수치형 피처
NUM_FEATURES = [
    "GRND_NOFL",            # 지상층수
    "UDGD_NOFL",            # 지하층수
    "BLDG_GFA",             # 연면적
    "BTTM_AREA",            # 바닥면적
    "HR_UNIT_HUM",          # 습도
    "HR_UNIT_ARTMP",        # 기온
    "FIRE_MONTH",           # 발화월 (RCPT_DT에서 추출)
    "FIRE_HOUR",            # 발화시 (RCPT_DT에서 추출)
]

# 이진 피처
BIN_FEATURES = [
    "MUB_YN",                       # 다중이용업소 여부
    "FIRE_INSRNC_OBLG_TRGT_YN",    # 화재보험 의무대상
    "ARSON_MNG_TRGT_YN",           # 방화관리대상
]

# 파생 피처 (코드에서 생성)
DERIVED_FEATURES = [
    "NIGHT_FLAG",           # 야간 (21~06)
    "EARLY_MORNING",        # 새벽 (00~06)
    "PEAK_HOUR",            # 피크 (10~20)
    "SEASON",               # 계절 (0-3)
    "IS_HIGH_RISE",         # 고층 (15층+)
    "SUPER_HIGH_RISE",      # 초고층 (30층+)
    "IS_LARGE_BUILDING",    # 대형 (5000m²+)
    "IS_SUPER_LARGE",       # 초대형 (20000m²+)
    "HIGH_RISK_STRUCT",     # 고위험구조 (목조/샌드위치/컨테이너)
    "LOW_HUMIDITY",         # 저습도 (<30)
    "VERY_LOW_HUMIDITY",    # 초저습도 (<20)
    "STRONG_WIND",          # 강풍
    "EXTREME_WIND",         # 극한풍
    "COMPOSITE_RISK",       # 복합위험도
]

ALL_FEATURES = CAT_FEATURES + NUM_FEATURES + BIN_FEATURES + DERIVED_FEATURES


def load_all_raw() -> pd.DataFrame:
    """2019-2023 원본 CSV 전체 로드."""
    frames = []
    for path in RAW_FILES:
        if not path.exists():
            print(f"  [SKIP] {path}")
            continue
        df = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
        year = str(path).split("_")[0][-4:] if "2019" not in str(path) else "2019"
        # RCPT_DT에서 연도 추출 시도
        print(f"  [LOAD] {path.name}: {len(df)}건")
        frames.append(df)
    combined = pd.concat(frames, ignore_index=True)
    print(f"\n  전체 로드: {len(combined)}건")
    return combined


def define_risk_label(df: pd.DataFrame) -> pd.Series:
    """실제 피해 기반 RISK_LABEL 정의.

    HIGH(1): 사망>0 OR 부상>=2 OR 재산피해>=1000만원
    LOW(0): 나머지
    """
    dth = pd.to_numeric(df["DTH_CNT"], errors="coerce").fillna(0).astype(int)
    inj = pd.to_numeric(df["INJPSN_CNT"], errors="coerce").fillna(0).astype(int)
    dmg = pd.to_numeric(df["PRPT_DAM_AMT"], errors="coerce").fillna(0).astype(int)

    label = ((dth > 0) | (inj >= 2) | (dmg >= 1000)).astype(int)
    print(f"\n  RISK_LABEL 분포: HIGH={label.sum()} ({label.mean()*100:.1f}%), LOW={len(label)-label.sum()} ({(1-label.mean())*100:.1f}%)")
    return label


def extract_temporal(df: pd.DataFrame) -> pd.DataFrame:
    """RCPT_DT (yyyyMMddHHmmss)에서 월/시 추출."""
    rcpt = df["RCPT_DT"].astype(str).str.strip()
    df["FIRE_MONTH"] = pd.to_numeric(rcpt.str[4:6], errors="coerce").fillna(1).astype(int)
    df["FIRE_HOUR"] = pd.to_numeric(rcpt.str[8:10], errors="coerce").fillna(12).astype(int)
    return df


def fill_missing(df: pd.DataFrame) -> pd.DataFrame:
    """결측치 처리."""
    # 수치형: 0으로
    for col in ["GRND_NOFL", "UDGD_NOFL", "BLDG_GFA", "BTTM_AREA",
                 "HR_UNIT_HUM", "HR_UNIT_ARTMP"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # 범주형: "미상"으로
    for col in CAT_FEATURES:
        df[col] = df[col].fillna("미상").astype(str).str.strip()
        df[col] = df[col].replace("", "미상")

    # 이진형: "N"으로
    for col in BIN_FEATURES:
        df[col] = df[col].fillna("N").astype(str).str.strip().str.upper()
        df[col] = df[col].map({"Y": 1, "N": 0}).fillna(0).astype(int)

    return df


def create_derived(df: pd.DataFrame) -> pd.DataFrame:
    """파생 피처 생성."""
    hour = df["FIRE_HOUR"].astype(int)
    month = df["FIRE_MONTH"].astype(int)
    floors = df["GRND_NOFL"].astype(float)
    area = df["BLDG_GFA"].astype(float)
    humidity = df["HR_UNIT_HUM"].astype(float)
    wind = df["HR_UNIT_WSPD_INFO"].astype(str)
    struct = df["BLDG_STRCTR_NM"].astype(str)

    df["NIGHT_FLAG"] = ((hour >= 21) | (hour < 6)).astype(int)
    df["EARLY_MORNING"] = ((hour >= 0) & (hour < 6)).astype(int)
    df["PEAK_HOUR"] = ((hour >= 10) & (hour < 20)).astype(int)

    conditions = [month.isin([12, 1, 2]), month.isin([3, 4, 5]),
                  month.isin([6, 7, 8]), month.isin([9, 10, 11])]
    df["SEASON"] = np.select(conditions, [0, 1, 2, 3], default=0)

    df["IS_HIGH_RISE"] = (floors >= 15).astype(int)
    df["SUPER_HIGH_RISE"] = (floors >= 30).astype(int)
    df["IS_LARGE_BUILDING"] = (area >= 5000).astype(int)
    df["IS_SUPER_LARGE"] = (area >= 20000).astype(int)

    high_risk = {"목조", "샌드위치패널조", "컨테이너조", "연와조"}
    df["HIGH_RISK_STRUCT"] = struct.isin(high_risk).astype(int)

    df["LOW_HUMIDITY"] = (humidity < 30).astype(int)
    df["VERY_LOW_HUMIDITY"] = (humidity < 20).astype(int)

    strong_winds = {"9~12 m/s", "12 m/s 이상", "18 m/s 이상"}
    extreme_winds = {"12 m/s 이상", "18 m/s 이상"}
    df["STRONG_WIND"] = wind.isin(strong_winds).astype(int)
    df["EXTREME_WIND"] = wind.isin(extreme_winds).astype(int)

    df["COMPOSITE_RISK"] = (
        df["IS_HIGH_RISE"] + df["STRONG_WIND"] +
        df["NIGHT_FLAG"] + df["HIGH_RISK_STRUCT"]
    )

    return df


def encode_categoricals(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """범주형 피처를 LabelEncoder로 변환."""
    label_encoders = {}
    for col in CAT_FEATURES:
        le = LabelEncoder()
        df[col] = le.fit_transform(df[col])
        label_encoders[col] = le
        print(f"  {col}: {len(le.classes_)}개 클래스")

    # SEASON도 인코더에 추가 (추론 시 호환성)
    le_season = LabelEncoder()
    le_season.classes_ = np.array([0, 1, 2, 3])
    label_encoders["SEASON"] = le_season

    return df, label_encoders


def train_model(X_train, y_train, X_test, y_test):
    """XGBoost 학습."""
    # 클래스 불균형 보정
    n_pos = y_train.sum()
    n_neg = len(y_train) - n_pos
    scale = n_neg / max(n_pos, 1)

    model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=8,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=scale,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=50,
    )
    return model


def main():
    print("=" * 60)
    print("  XGBoost 화재 위험도 모델 — 피처 확장 재학습")
    print("=" * 60)

    # [1] 원본 로드
    print("\n[1/6] 원본 데이터 로드...")
    df = load_all_raw()

    # [2] 라벨 정의
    print("\n[2/6] RISK_LABEL 정의 (실제 피해 기반)...")
    df["RISK_LABEL"] = define_risk_label(df)

    # [3] 시간 추출 + 결측치 + 파생
    print("\n[3/6] 피처 전처리...")
    df = extract_temporal(df)
    df = fill_missing(df)
    df = create_derived(df)

    # [4] 범주형 인코딩
    print("\n[4/6] 범주형 인코딩...")
    df, label_encoders = encode_categoricals(df)

    # 피처 행렬
    X = df[ALL_FEATURES].copy()
    y = df["RISK_LABEL"]

    # 타입 정리
    for col in X.columns:
        X[col] = pd.to_numeric(X[col], errors="coerce").fillna(0)

    print(f"\n  최종 피처 수: {X.shape[1]}")
    print(f"  최종 데이터 수: {X.shape[0]}")
    print(f"  피처 목록: {list(X.columns)}")

    # [5] 학습
    print("\n[5/6] XGBoost 학습...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"  Train: {len(X_train)}, Test: {len(X_test)}")

    model = train_model(X_train, y_train, X_test, y_test)

    # 평가
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    print("\n" + classification_report(y_test, y_pred, target_names=["LOW", "HIGH"]))
    print(f"  ROC AUC: {roc_auc_score(y_test, y_prob):.4f}")

    # Feature importance
    importances = model.feature_importances_
    feat_imp = sorted(zip(ALL_FEATURES, importances), key=lambda x: x[1], reverse=True)
    print("\n  Top 10 Feature Importance:")
    for name, imp in feat_imp[:10]:
        print(f"    {name:30s} {imp:.4f}")

    # [6] 저장
    print("\n[6/6] 모델 저장...")
    MODEL_DIR.mkdir(exist_ok=True)

    # 기존 모델 백업
    old_model = MODEL_DIR / "xgboost_fire_model.pkl"
    if old_model.exists():
        backup = MODEL_DIR / "xgboost_fire_model_v1_backup.pkl"
        old_model.rename(backup)
        print(f"  기존 모델 백업: {backup.name}")

    old_enc = MODEL_DIR / "label_encoders.pkl"
    if old_enc.exists():
        backup = MODEL_DIR / "label_encoders_v1_backup.pkl"
        old_enc.rename(backup)
        print(f"  기존 인코더 백업: {backup.name}")

    with open(MODEL_DIR / "xgboost_fire_model.pkl", "wb") as f:
        pickle.dump(model, f)
    with open(MODEL_DIR / "label_encoders.pkl", "wb") as f:
        pickle.dump(label_encoders, f)

    # 전처리된 데이터 저장 (디버깅용)
    export = df[ALL_FEATURES + ["RISK_LABEL"]].copy()
    export.to_csv(DATA_DIR / "preprocessed_fire_data_v2.csv", index=False)
    print(f"  전처리 데이터: preprocessed_fire_data_v2.csv ({len(export)}건)")

    print("\n" + "=" * 60)
    print("  재학습 완료!")
    print(f"  모델: {MODEL_DIR / 'xgboost_fire_model.pkl'}")
    print(f"  인코더: {MODEL_DIR / 'label_encoders.pkl'}")
    print(f"  피처 수: 8 → {len(ALL_FEATURES)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
