import requests
import urllib.parse

def test_api():
    key = "b12b32e2b0d62ee1c1ea36771ff2af51345e873020fc495a54a74901468f10d8"
    unquoted_key = urllib.parse.unquote(key)
    
    # 1. Test data.go.kr (Commercial Property Trade)
    # The user provided: https://apis.data.go.kr/1613000/RTMSDataSvcNrgTrade
    # Usually the operation is appended.
    url = "http://apis.data.go.kr/1613000/RTMSDataSvcNrgTrade/getRTMSDataSvcNrgTrade"
    
    params = {
        "serviceKey": unquoted_key,
        "LAWD_CD": "11110",
        "DEAL_YMD": "202401"
    }
    
    print(f"--- Testing data.go.kr with provided key ---")
    try:
        # Try both encoded and unquoted just in case
        res1 = requests.get(url, params=params, timeout=10)
        print(f"Attempt 1 (params dict): Status {res1.status_code}")
        print(f"Content: {res1.text[:200]}")
        
        # Sometime serviceKey must be passed as a string in the URL to avoid double encoding
        full_url = f"{url}?serviceKey={key}&LAWD_CD=11110&DEAL_YMD=202401"
        res2 = requests.get(full_url, timeout=10)
        print(f"\nAttempt 2 (raw URL): Status {res2.status_code}")
        print(f"Content: {res2.text[:200]}")
        
    except Exception as e:
        print(f"Error testing data.go.kr: {e}")

    # 2. Test VWorld (Since format matches 64-char hex)
    vworld_url = "https://api.vworld.kr/req/data"
    vparams = {
        "service": "data",
        "version": "2.0",
        "request": "GetFeature",
        "data": "LT_C_UQ111",
        "key": key,
        "domain": "localhost"
    }
    
    print(f"\n--- Testing VWorld (format match) ---")
    try:
        res3 = requests.get(vworld_url, params=vparams, timeout=10)
        print(f"VWorld Status: {res3.status_code}")
        print(f"VWorld Content: {res3.text[:200]}")
    except Exception as e:
        print(f"Error testing VWorld: {e}")

if __name__ == "__main__":
    test_api()
