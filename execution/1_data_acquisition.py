import os
import requests
import pandas as pd
import xml.etree.ElementTree as ET
from dotenv import load_dotenv

load_dotenv()

MOLIT_KEY = os.getenv("MOLIT_SERVICE_KEY")
SBIZ_KEY = os.getenv("SBIZ_SERVICE_KEY")

# 분석 대상 지역 코드 (법정동 코드 앞 5자리)
TARGET_DISTRICTS = {
    "종로구": "11110",
    "강남구": "11680",
    "마포구": "11440",
    "서초구": "11650",
    "용산구": "11170",
}

DEAL_YMD = "202401"

RAW_DIR = ".tmp/raw"


def fetch_apt_trade(lawd_cd: str, deal_ymd: str) -> pd.DataFrame:
    url = "http://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade"
    rows = []
    page = 1
    while True:
        params = {
            "serviceKey": MOLIT_KEY,
            "LAWD_CD": lawd_cd,
            "DEAL_YMD": deal_ymd,
            "numOfRows": "1000",
            "pageNo": str(page),
        }
        try:
            resp = requests.get(url, params=params, timeout=15)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            items = root.findall(".//item")
            if not items:
                break
            for item in items:
                rows.append({child.tag: child.text for child in item})
            page += 1
            if len(items) < 1000:
                break
        except Exception as e:
            print(f"  [APT] 오류 (구역={lawd_cd}): {e}")
            break
    return pd.DataFrame(rows)


def fetch_nrg_trade(lawd_cd: str, deal_ymd: str) -> pd.DataFrame:
    url = "http://apis.data.go.kr/1613000/RTMSDataSvcNrgTrade/getRTMSDataSvcNrgTrade"
    rows = []
    page = 1
    while True:
        params = {
            "serviceKey": MOLIT_KEY,
            "LAWD_CD": lawd_cd,
            "DEAL_YMD": deal_ymd,
            "numOfRows": "1000",
            "pageNo": str(page),
        }
        try:
            resp = requests.get(url, params=params, timeout=15)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            items = root.findall(".//item")
            if not items:
                break
            for item in items:
                rows.append({child.tag: child.text for child in item})
            page += 1
            if len(items) < 1000:
                break
        except Exception as e:
            print(f"  [NRG] 오류 (구역={lawd_cd}): {e}")
            break
    return pd.DataFrame(rows)


def fetch_store_info(adong_cd: str, page_no: int = 1, num_of_rows: int = 1000) -> pd.DataFrame:
    """소상공인시장진흥공단 상가(상권)정보 API"""
    url = "http://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong"
    params = {
        "serviceKey": SBIZ_KEY,
        "pageNo": str(page_no),
        "numOfRows": str(num_of_rows),
        "divId": "adongCd",
        "key": adong_cd,
        "type": "json",
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        body = data.get("body", {})
        items = body.get("items", [])
        return pd.DataFrame(items)
    except Exception as e:
        print(f"  [STORE] 오류 (dong={adong_cd}): {e}")
        return pd.DataFrame()


# 주요 행정동 코드 (강남구 일부 + 종로구 일부)
ADONG_CODES = {
    "강남구_삼성1동": "1168058000",
    "강남구_역삼1동": "1168053000",
    "강남구_청담동": "1168057000",
    "종로구_종로1가": "1111010100",
    "마포구_서교동": "1144068000",
}


def main():
    if not MOLIT_KEY:
        print("오류: .env에 MOLIT_SERVICE_KEY가 없습니다.")
        return

    os.makedirs(RAW_DIR, exist_ok=True)
    print("=== [Layer 3] Data Acquisition ===")

    # 1. 아파트 실거래가
    print("\n[1/3] 아파트 실거래가 수집 중...")
    apt_frames = []
    for name, code in TARGET_DISTRICTS.items():
        print(f"  {name} ({code})...")
        df = fetch_apt_trade(code, DEAL_YMD)
        if not df.empty:
            df["district"] = name
            apt_frames.append(df)
            print(f"    → {len(df)}건")
    if apt_frames:
        df_apt = pd.concat(apt_frames, ignore_index=True)
        df_apt.to_csv(os.path.join(RAW_DIR, "apt_trade_raw.csv"), index=False, encoding="utf-8-sig")
        print(f"  저장 완료: apt_trade_raw.csv ({len(df_apt)}건)")

    # 2. 비주거용 실거래가 (상가/오피스)
    print("\n[2/3] 비주거용(상가) 실거래가 수집 중...")
    nrg_frames = []
    for name, code in TARGET_DISTRICTS.items():
        print(f"  {name} ({code})...")
        df = fetch_nrg_trade(code, DEAL_YMD)
        if not df.empty:
            df["district"] = name
            nrg_frames.append(df)
            print(f"    → {len(df)}건")
    if nrg_frames:
        df_nrg = pd.concat(nrg_frames, ignore_index=True)
        df_nrg.to_csv(os.path.join(RAW_DIR, "nrg_trade_raw.csv"), index=False, encoding="utf-8-sig")
        print(f"  저장 완료: nrg_trade_raw.csv ({len(df_nrg)}건)")

    # 3. 소상공인 상가정보 (브랜드 위치 데이터)
    print("\n[3/3] 소상공인 상가정보 수집 중...")
    if not SBIZ_KEY:
        print("  경고: SBIZ_SERVICE_KEY 없음. store_info_sample.csv가 있으면 그것을 사용합니다.")
    else:
        store_frames = []
        for name, code in ADONG_CODES.items():
            print(f"  {name} ({code})...")
            df = fetch_store_info(code)
            if not df.empty:
                store_frames.append(df)
                print(f"    → {len(df)}건")
        if store_frames:
            df_store = pd.concat(store_frames, ignore_index=True)
            df_store.to_csv(os.path.join(RAW_DIR, "store_info_raw.csv"), index=False, encoding="utf-8-sig")
            print(f"  저장 완료: store_info_raw.csv ({len(df_store)}건)")
        else:
            print("  상가정보 수집 실패. store_info_sample.csv로 폴백합니다.")

    print("\n=== 데이터 수집 완료 ===")


if __name__ == "__main__":
    main()
