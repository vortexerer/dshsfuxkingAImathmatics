# 공공자전거 데이터 요약 스크립트

## 사용 순서

### 1) 필요 패키지 설치 (최초 1번)
```bash
pip install pandas
```

### 2) 스크립트의 파일 경로 수정
`aggregate.py` 상단의 `CITY_FILES` 딕셔너리를 네 컴퓨터 실제 경로로 수정.

```python
CITY_FILES = {
    "daejeon": r"C:\Users\너이름\Downloads\대전타슈_2025.csv",
    ...
}
```

### 3) 실행
```bash
python aggregate.py
```

### 4) 결과 확인
`data/summary/` 폴더에 다음 파일들이 생긴다 (총 수십 KB):
- `all_cities_summary.csv` ← 4개 도시 핵심 지표 마스터 표
- `{도시}_summary.csv` ← 도시별 요약
- `{도시}_top_stations.csv` ← 인기 대여소 TOP 50
- `daejeon_by_district.csv` ← 대전 구별 이용
- `seoul_by_gender.csv` ← 서울 성별 이용

### 5) GitHub에 push
`data/summary/` 폴더만 commit & push 하면 됨. **원본 8.74GB는 올리지 말 것.**

## 주의사항

- **세종시 단위 확인 필요**: 주행시간이 분 단위인지, 주행거리가 km/m 중 뭔지 직접 1~2행 열어서 확인하고 스크립트 주석에 표시된 부분 수정.
- **창원시 이용시간**: 출발/도착 시간 데이터가 실제로 들어있으면 코드 추가로 계산 가능. 비어있으면 평균 이용시간은 NaN.
- **인코딩 오류 나면**: `aggregate.py`의 `try_read_csv` 함수에 인코딩 추가 (예: `mskorean`).
- **메모리 부족**: `CHUNK = 500_000`을 `100_000`으로 줄이기.

## 결과 파일이 만들어지면

GitHub에 push 후 Claude에게 "요약 데이터 올렸어"라고 알려주면, 그때부터 분석·시각화 단계로 들어간다.
