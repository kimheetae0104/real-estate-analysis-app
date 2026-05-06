# 2. 공간 데이터 병합 및 Feature 엔지니어링

## 목표 (Goal)
상가 위치 데이터와 공시지가를 500m × 500m 격자 단위로 집계하여 ML 모델용 통합 데이터프레임 생성

## 입력 (Inputs) — 우선순위 순
| 데이터 | 우선 파일 | 폴백 파일 |
|--------|----------|----------|
| 상가(브랜드) 위치 | `store_info_raw.csv` | `store_info_sample.csv` |
| 공시지가 | `land_price_sample.csv` ← **좌표 포함** | `nrg_trade_raw.csv` (좌표 없음) |

## 실행 스크립트 (Tool)
```bash
python execution/2_data_preprocessing.py
```

## 출력 (Outputs)
- `.tmp/processed/merged_grid_data.csv`
  - 컬럼: `grid_id`, `count_스타벅스`, ..., `count_bhc`, `행정구`, `grid_lat`, `grid_lon`, `avg_land_price`, `med_land_price`, `price_count`

## 500m 격자 계산 방식
- 위도 step: `0.0045`도 ≈ 500m (서울 기준)
- 경도 step: `0.0055`도 ≈ 500m (서울 기준)
- `grid_id = f"{floor(lat/0.0045)*0.0045:.4f}_{floor(lon/0.0055)*0.0055:.4f}"`

## 지원 브랜드 (17개)
스타벅스, 올리브영, 다이소, 맥도날드, CU편의점, GS25, 세븐일레븐, 이마트24,
버거킹, 롯데리아, 이디야, 투썸플레이스, 파리바게뜨, 뚜레쥬르, BBQ, 교촌치킨, bhc

## 공시지가 매칭 전략 (2단계 폴백)
1. **격자 단위 매칭**: 동일 grid_id로 inner join
2. **구 수준 폴백**: 격자 매칭 실패 시 행정구별 평균값으로 left join
3. **전체 평균 폴백**: 구 매칭도 실패 시 전체 평균 사용

## 중요: 데이터 지역 일치 주의
- `land_price_sample.csv`는 강남구·금천구 위주 (위도 37.47~37.51)
- `nrg_trade_raw.csv`는 종로구 위주 → `sggNm` 컬럼으로 행정구 식별 (district 컬럼 없음)
- 두 소스 지역이 다르면 격자 매칭 0건 → 구 수준 폴백으로 자동 처리됨

## 엣지 케이스
- 좌표 누락 행 자동 제거 (dropna on 위도/경도)
- 브랜드명 대소문자 무관 매칭 (upper() 비교)
- grid_lat/grid_lon: 격자 중심 좌표 (4단계 시각화에 필수)
