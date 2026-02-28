import os
import requests
import pandas as pd
import xml.etree.ElementTree as ET
from dotenv import load_dotenv

def fetch_apt_trade_data(service_key, lawd_cd, deal_ymd):
    url = "http://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade"
    params = {
        'serviceKey': service_key,
        'LAWD_CD': lawd_cd,
        'DEAL_YMD': deal_ymd,
        'numOfRows': '100'
    }
    try:
        response = requests.get(url, params=params, timeout=15)
        if response.status_code == 200:
            root = ET.fromstring(response.content)
            items = root.findall('.//item')
            data = []
            for item in items:
                item_dict = {child.tag: child.text for child in item}
                data.append(item_dict)
            return pd.DataFrame(data)
        else:
            print(f"API Error: {response.status_code}")
            return None
    except Exception as e:
        print(f"Error fetching data: {e}")
        return None

def fetch_nrg_trade_data(service_key, lawd_cd, deal_ymd):
    url = "http://apis.data.go.kr/1613000/RTMSDataSvcNrgTrade/getRTMSDataSvcNrgTrade"
    params = {
        'serviceKey': service_key,
        'LAWD_CD': lawd_cd,
        'DEAL_YMD': deal_ymd,
        'numOfRows': '100'
    }
    try:
        response = requests.get(url, params=params, timeout=15)
        if response.status_code == 200:
            root = ET.fromstring(response.content)
            items = root.findall('.//item')
            data = []
            for item in items:
                item_dict = {child.tag: child.text for child in item}
                data.append(item_dict)
            return pd.DataFrame(data)
        else:
            print(f"API Error (NrgTrade): {response.status_code}")
            return None
    except Exception as e:
        print(f"Error fetching NrgTrade: {e}")
        return None

def main():
    load_dotenv()
    service_key = "b12b32e2b0d62ee1c1ea36771ff2af51345e873020fc495a54a74901468f10d8"
    
    raw_dir = ".tmp/raw"
    os.makedirs(raw_dir, exist_ok=True)
    
    print("=== [Layer 3] Data Acquisition (Real Data from MOLIT) ===")
    
    # 1. Fetch Apartment Trade Data 
    print("Fetching Apartment Trade data for Jongno-gu (11110)...")
    df_apt = fetch_apt_trade_data(service_key, '11110', '202401')
    if df_apt is not None and not df_apt.empty:
        df_apt.to_csv(os.path.join(raw_dir, "apt_trade_raw.csv"), index=False, encoding='utf-8-sig')
        print(f"Successfully saved {len(df_apt)} Apartment records.")

    # 2. Fetch Commercial (Nrg) Trade Data
    print("Fetching Commercial (Non-Res) Trade data for Jongno-gu (11110)...")
    df_nrg = fetch_nrg_trade_data(service_key, '11110', '202401')
    if df_nrg is not None and not df_nrg.empty:
        df_nrg.to_csv(os.path.join(raw_dir, "nrg_trade_raw.csv"), index=False, encoding='utf-8-sig')
        print(f"Successfully saved {len(df_nrg)} Commercial records.")

    print("\nData acquisition complete. Real data is now staged in .tmp/raw/")


if __name__ == "__main__":
    main()
