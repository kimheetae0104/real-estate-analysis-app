import os
import re
import pandas as pd
import numpy as np

RAW_DIR = ".tmp/raw"
PROCESSED_DIR = ".tmp/processed"

# 500m 격자: 위도 약 0.0045도 ≈ 500m, 경도 약 0.0055도 ≈ 500m (서울 기준)
GRID_LAT_STEP = 0.0045
GRID_LON_STEP = 0.0055

BRANDS = {
    "스타벅스": ["스타벅스", "STARBUCKS"],
    "올리브영": ["올리브영", "OLIVE YOUNG"],
    "다이소": ["다이소", "DAISO"],
    "맥도날드": ["맥도날드", "McDonald"],
    "CU편의점": ["CU", "씨유"],
    "GS25": ["GS25", "GS 25"],
    "세븐일레븐": ["세븐일레븐", "7-Eleven", "7eleven"],
    "이마트24": ["이마트24", "emart24"],
    "버거킹": ["버거킹", "BURGER KING"],
    "롯데리아": ["롯데리아", "LOTTERIA"],
    "이디야": ["이디야", "EDIYA"],
    "투썸플레이스": ["투썸", "TWOSOME"],
    "파리바게뜨": ["파리바게뜨", "PARIS BAGUETTE"],
    "뚜레쥬르": ["뚜레쥬르", "TOUS les JOURS"],
    "BBQ": ["BBQ", "비비큐"],
    "교촌치킨": ["교촌", "kyochon"],
    "bhc": ["bhc", "BHC"],
}


def assign_grid_id(lat: float, lon: float) -> str:
    grid_lat = np.floor(lat / GRID_LAT_STEP) * GRID_LAT_STEP
    grid_lon = np.floor(lon / GRID_LON_STEP) * GRID_LON_STEP
    return f"{grid_lat:.4f}_{grid_lon:.4f}"


def detect_brand(name: str) -> str | None:
    if not isinstance(name, str):
        return None
    name_upper = name.upper()
    for brand, keywords in BRANDS.items():
        for kw in keywords:
            if kw.upper() in name_upper:
                return brand
    return None


def load_store_data() -> pd.DataFrame:
    """상가정보 로드 — API 수집본 우선, 없으면 샘플 사용"""
    raw_path = os.path.join(RAW_DIR, "store_info_raw.csv")
    sample_path = os.path.join(RAW_DIR, "store_info_sample.csv")

    if os.path.exists(raw_path):
        print(f"  store_info_raw.csv 사용")
        df = pd.read_csv(raw_path)
        # 소상공인 API 컬럼 매핑
        col_map = {
            "bizesNm": "상호명",
            "lat": "위도",
            "lon": "경도",
            "signguNm": "행정구",
            "lnoAdr": "주소",
        }
        df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
        return df
    elif os.path.exists(sample_path):
        print(f"  store_info_sample.csv 사용 (폴백)")
        for enc in ["utf-8-sig", "cp949", "euc-kr"]:
            try:
                return pd.read_csv(sample_path, encoding=enc)
            except Exception:
                continue
    print("  경고: 상가정보 파일 없음")
    return pd.DataFrame()


def load_land_price_data() -> pd.DataFrame:
    """공시지가 — 좌표 포함 표준지 공시지가 샘플 우선, 없으면 nrg 실거래가 대용"""
    nrg_path = os.path.join(RAW_DIR, "nrg_trade_raw.csv")
    sample_path = os.path.join(RAW_DIR, "land_price_sample.csv")

    # 표준지 공시지가 샘플 (위경도 있음) 우선 사용
    if os.path.exists(sample_path):
        print(f"  land_price_sample.csv 사용 (표준지 공시지가)")
        for enc in ["utf-8-sig", "cp949", "euc-kr", "utf-8"]:
            try:
                df = pd.read_csv(sample_path, encoding=enc)
                df = df.rename(columns={"lat": "위도", "lng": "경도", "lon": "경도"})
                if "행정구" not in df.columns:
                    df["행정구"] = "강남구"  # sample 데이터는 강남구 기준
                return df[["위도", "경도", "행정구", "공시지가"]].dropna()
            except Exception:
                continue

    if os.path.exists(nrg_path):
        print(f"  nrg_trade_raw.csv 사용 (상가 실거래가 → 공시지가 대용)")
        df = pd.read_csv(nrg_path)

        # 단가(만원/㎡) 계산
        if "dealAmount" in df.columns and "buildingAr" in df.columns:
            df["dealAmount_num"] = (
                df["dealAmount"].astype(str).str.replace(",", "").str.strip()
            )
            df["dealAmount_num"] = pd.to_numeric(df["dealAmount_num"], errors="coerce")
            df["buildingAr_num"] = pd.to_numeric(
                df["buildingAr"].astype(str).str.strip(), errors="coerce"
            )
            mask = (df["buildingAr_num"] > 0) & df["dealAmount_num"].notna()
            df = df[mask].copy()
            # 만원 → 원 변환, 단가(원/㎡)
            df["공시지가"] = (df["dealAmount_num"] * 10000) / df["buildingAr_num"]

        # 지역 → 좌표 근사값 (구별 중심좌표)
        DISTRICT_COORDS = {
            "종로구": (37.5730, 126.9794),
            "강남구": (37.4979, 127.0276),
            "마포구": (37.5663, 126.9016),
            "서초구": (37.4837, 127.0324),
            "용산구": (37.5311, 126.9810),
        }
        np.random.seed(42)
        lats, lons = [], []
        for _, row in df.iterrows():
            # district 없으면 sggNm 사용 (MOLIT API 응답 필드명)
            dist = str(row.get("district", row.get("sggNm", "")))
            base = DISTRICT_COORDS.get(dist, (37.5665, 126.9780))
            lats.append(base[0] + np.random.uniform(-0.025, 0.025))
            lons.append(base[1] + np.random.uniform(-0.025, 0.025))
        df["위도"] = lats
        df["경도"] = lons
        dist_col = "district" if "district" in df.columns else ("sggNm" if "sggNm" in df.columns else None)
        df["행정구"] = df[dist_col] if dist_col else "알수없음"
        return df[["위도", "경도", "행정구", "공시지가"]].dropna()

    elif os.path.exists(sample_path):
        print(f"  land_price_sample.csv 사용 (폴백)")
        for enc in ["utf-8-sig", "cp949", "euc-kr"]:
            try:
                return pd.read_csv(sample_path, encoding=enc)
            except Exception:
                continue
    print("  경고: 공시지가 파일 없음")
    return pd.DataFrame()


def main():
    print("=== [Layer 3] Data Preprocessing & Grid Mapping ===")
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    # 1. 데이터 로드
    print("\n[1/4] 데이터 로드 중...")
    store_df = load_store_data()
    land_df = load_land_price_data()

    if store_df.empty or land_df.empty:
        print("오류: 필수 데이터 파일이 없습니다. 1_data_acquisition.py를 먼저 실행하세요.")
        return

    # 2. 좌표 정제
    print(f"\n[2/4] 좌표 정제 중...")
    for df in [store_df, land_df]:
        for col in ["위도", "경도"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

    store_df = store_df.dropna(subset=["위도", "경도"])
    land_df = land_df.dropna(subset=["위도", "경도"])
    print(f"  상가: {len(store_df)}건, 공시지가: {len(land_df)}건")

    # 3. 격자 ID 할당 (실제 500m 격자)
    print(f"\n[3/4] 500m 격자 매핑 중...")
    store_df["grid_id"] = store_df.apply(
        lambda r: assign_grid_id(r["위도"], r["경도"]), axis=1
    )
    land_df["grid_id"] = land_df.apply(
        lambda r: assign_grid_id(r["위도"], r["경도"]), axis=1
    )

    # 4. 브랜드 피처 엔지니어링
    store_df["brand"] = store_df["상호명"].apply(detect_brand)
    brand_cols = list(BRANDS.keys())

    for brand in brand_cols:
        store_df[f"count_{brand}"] = (store_df["brand"] == brand).astype(int)

    grid_features = (
        store_df.groupby("grid_id")[[f"count_{b}" for b in brand_cols]]
        .sum()
        .reset_index()
    )

    # 격자별 대표 행정구
    if "행정구" in store_df.columns:
        grid_region = store_df.groupby("grid_id")["행정구"].agg(
            lambda x: x.mode()[0] if not x.empty else "알수없음"
        ).reset_index()
        grid_features = pd.merge(grid_features, grid_region, on="grid_id", how="left")
    else:
        grid_features["행정구"] = "알수없음"

    # 격자별 격자 중심 좌표 저장 (시각화용)
    store_df["grid_lat"] = store_df["위도"].apply(
        lambda lat: np.floor(lat / GRID_LAT_STEP) * GRID_LAT_STEP + GRID_LAT_STEP / 2
    )
    store_df["grid_lon"] = store_df["경도"].apply(
        lambda lon: np.floor(lon / GRID_LON_STEP) * GRID_LON_STEP + GRID_LON_STEP / 2
    )
    grid_coords = store_df.groupby("grid_id")[["grid_lat", "grid_lon"]].first().reset_index()
    grid_features = pd.merge(grid_features, grid_coords, on="grid_id", how="left")

    # 공시지가 집계 — 격자 단위로 매칭 먼저 시도, 없으면 구(행정구) 수준으로 폴백
    grid_prices = (
        land_df.groupby("grid_id")["공시지가"]
        .agg(["mean", "median", "count"])
        .reset_index()
        .rename(columns={"mean": "avg_land_price", "median": "med_land_price", "count": "price_count"})
    )

    merged = pd.merge(grid_features, grid_prices, on="grid_id", how="left")

    # 격자 매칭 실패한 행은 구 수준 평균으로 채움
    if merged["avg_land_price"].isna().all() or len(merged[merged["avg_land_price"].notna()]) == 0:
        print("  격자 단위 매칭 없음 → 구(행정구) 수준 평균 공시지가로 대체")
        district_prices = (
            land_df.groupby("행정구")["공시지가"]
            .agg(["mean", "median", "count"])
            .reset_index()
            .rename(columns={"mean": "avg_land_price", "median": "med_land_price", "count": "price_count"})
        )
        merged = merged.drop(columns=["avg_land_price", "med_land_price", "price_count"], errors="ignore")
        merged = pd.merge(merged, district_prices, on="행정구", how="left")

        # 여전히 없으면 전체 평균으로
        overall_avg = land_df["공시지가"].mean()
        merged["avg_land_price"] = merged["avg_land_price"].fillna(overall_avg)
        merged["med_land_price"] = merged["med_land_price"].fillna(overall_avg)
        merged["price_count"] = merged["price_count"].fillna(0)

    merged = merged[merged["avg_land_price"] > 0]

    out_path = os.path.join(PROCESSED_DIR, "merged_grid_data.csv")
    merged.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"\n[4/4] 저장 완료: {out_path}")
    print(f"  격자 수: {len(merged)}, 피처 수: {merged.shape[1]}")
    print(f"  브랜드 컬럼: {[c for c in merged.columns if c.startswith('count_')]}")


if __name__ == "__main__":
    main()
