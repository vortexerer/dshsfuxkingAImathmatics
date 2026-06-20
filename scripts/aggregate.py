"""
공공자전거 4개 도시 (대전·서울·창원·세종) 원본 CSV → 요약 통계 추출
8.74GB 데이터를 수 KB 요약으로 줄여서 GitHub에 올릴 수 있게 만든다.

사용법:
    1. 아래 CITY_FILES의 경로를 네 컴퓨터 실제 파일 경로로 수정
    2. 터미널에서: python aggregate.py
    3. data/summary/ 폴더에 결과 CSV 4개 생긴다
    4. 그 결과 파일들만 GitHub에 push
"""

import pandas as pd
from pathlib import Path

# ===== 1. 네 컴퓨터의 실제 파일 경로로 바꿔줘 =====
CITY_FILES = {
    "daejeon": r"C:\path\to\daejeon_2025.csv",
    "seoul":   r"C:\path\to\seoul_2025.csv",
    "changwon":r"C:\path\to\changwon_2025.csv",
    "sejong":  r"C:\path\to\sejong_2025.csv",
}

# 결과 저장 위치 (수정 안 해도 됨)
OUT_DIR = Path("data/summary")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 청크 크기 (메모리 적으면 줄이고 많으면 늘려)
CHUNK = 500_000

# ===== 2. 도시별 컬럼 매핑 (원본 컬럼명 → 표준명) =====
CITY_COLS = {
    "daejeon": {
        "bike_id": "자전거번호",
        "start_station": "대여_대여소ID",
        "end_station":   "반납_대여소ID",
        "duration_min":  "이용시간(분)",
        "distance":      "이용거리(km)",
        "distance_unit": "km",
        "extra_group":   "대여_구",   # 지역(구) 분포용
    },
    "seoul": {
        "bike_id": "자전거번호",
        "start_station": "대여대여소ID",
        "end_station":   "반납대여소ID",
        "duration_min":  "이용시간(분)",
        "distance":      "이용거리(M)",
        "distance_unit": "m",
        "gender": "성별",
        "birth":  "생년",
        "user_type": "이용자종류",
    },
    "changwon": {
        "bike_id": "자전거번호",
        "start_station": "출발터미널",
        "end_station":   "도착터미널",
        # 시간 컬럼은 출발/도착 시간 차로 계산 (값이 있으면)
        "start_time": "출발시간",
        "end_time":   "도착시간",
    },
    "sejong": {
        "bike_id": "자전거고유번호",
        "start_station": "시작 대여소",
        "end_station":   "반납 대여소",
        "duration_min":  "주행시간",     # 분 단위 확정
        "distance":      "주행거리",
        "distance_unit": "?",            # km/m 확인 필요
        "transfer":      "환승 유무",
    },
}


def try_read_csv(path, chunksize):
    """한국 CSV는 인코딩이 들쭉날쭉하니 여러 개 시도"""
    for enc in ["utf-8", "utf-8-sig", "cp949", "euc-kr"]:
        try:
            return pd.read_csv(path, chunksize=chunksize, encoding=enc,
                               low_memory=False, on_bad_lines="skip")
        except (UnicodeDecodeError, LookupError):
            continue
    raise RuntimeError(f"인코딩 자동감지 실패: {path}")


def aggregate_city(city_name, file_path):
    print(f"\n=== {city_name} 시작: {file_path} ===")
    cols = CITY_COLS[city_name]

    total_rows = 0
    bikes = set()
    start_stations = set()
    end_stations = set()
    station_use = {}          # 대여소별 출발 건수
    duration_sum, duration_n = 0.0, 0
    distance_sum, distance_n = 0.0, 0
    group_counts = {}         # 대전 구별 카운트
    gender_counts = {}        # 서울 성별
    birth_sum, birth_n = 0, 0 # 서울 평균 출생년도
    usertype_counts = {}      # 서울 이용자종류
    transfer_counts = {}      # 세종 환승 유무

    reader = try_read_csv(file_path, CHUNK)
    for i, chunk in enumerate(reader):
        chunk.columns = [c.strip() for c in chunk.columns]
        n = len(chunk)
        total_rows += n

        # 자전거 unique
        if cols["bike_id"] in chunk.columns:
            bikes.update(chunk[cols["bike_id"]].dropna().unique().tolist())

        # 대여소 unique + 대여소별 카운트
        if cols["start_station"] in chunk.columns:
            s = chunk[cols["start_station"]].dropna()
            start_stations.update(s.unique().tolist())
            for k, v in s.value_counts().items():
                station_use[k] = station_use.get(k, 0) + int(v)
        if cols["end_station"] in chunk.columns:
            end_stations.update(chunk[cols["end_station"]].dropna().unique().tolist())

        # 이용시간 평균
        if cols.get("duration_min") and cols["duration_min"] in chunk.columns:
            d = pd.to_numeric(chunk[cols["duration_min"]], errors="coerce").dropna()
            duration_sum += d.sum()
            duration_n += len(d)

        # 이용거리 평균
        if cols.get("distance") and cols["distance"] in chunk.columns:
            d = pd.to_numeric(chunk[cols["distance"]], errors="coerce").dropna()
            distance_sum += d.sum()
            distance_n += len(d)

        # 대전: 구별 분포
        if cols.get("extra_group") and cols["extra_group"] in chunk.columns:
            for k, v in chunk[cols["extra_group"]].dropna().value_counts().items():
                group_counts[k] = group_counts.get(k, 0) + int(v)

        # 서울: 성별 / 생년
        if cols.get("gender") and cols["gender"] in chunk.columns:
            for k, v in chunk[cols["gender"]].dropna().value_counts().items():
                gender_counts[k] = gender_counts.get(k, 0) + int(v)
        if cols.get("birth") and cols["birth"] in chunk.columns:
            b = pd.to_numeric(chunk[cols["birth"]], errors="coerce").dropna()
            birth_sum += b.sum()
            birth_n += len(b)
        if cols.get("user_type") and cols["user_type"] in chunk.columns:
            for k, v in chunk[cols["user_type"]].dropna().value_counts().items():
                usertype_counts[k] = usertype_counts.get(k, 0) + int(v)

        # 세종: 환승 유무
        if cols.get("transfer") and cols["transfer"] in chunk.columns:
            for k, v in chunk[cols["transfer"]].dropna().value_counts().items():
                transfer_counts[k] = transfer_counts.get(k, 0) + int(v)

        print(f"  청크 {i+1} 처리: 누적 {total_rows:,}행")

    # ===== 결과 정리 =====
    summary = {
        "도시": city_name,
        "총_이용건수": total_rows,
        "운영_자전거수": len(bikes),
        "출발_대여소수": len(start_stations),
        "반납_대여소수": len(end_stations),
        "평균_이용시간(분)": (duration_sum / duration_n) if duration_n else None,
        "평균_이용거리": (distance_sum / distance_n) if distance_n else None,
        "거리단위": cols.get("distance_unit", ""),
        "자전거1대당_연간이용횟수": (total_rows / len(bikes)) if bikes else None,
        "대여소1개당_연간이용횟수": (total_rows / len(start_stations)) if start_stations else None,
    }
    if birth_n:
        summary["평균_출생년도"] = birth_sum / birth_n

    # 메인 요약
    pd.DataFrame([summary]).to_csv(
        OUT_DIR / f"{city_name}_summary.csv", index=False, encoding="utf-8-sig"
    )

    # 대여소별 상위 50개 (시각화/패턴 분석용)
    if station_use:
        top = pd.DataFrame(
            sorted(station_use.items(), key=lambda x: -x[1])[:50],
            columns=["대여소", "출발건수"]
        )
        top.to_csv(OUT_DIR / f"{city_name}_top_stations.csv",
                   index=False, encoding="utf-8-sig")

    # 대전 구별
    if group_counts:
        pd.DataFrame(sorted(group_counts.items(), key=lambda x: -x[1]),
                     columns=["구", "이용건수"]).to_csv(
            OUT_DIR / f"{city_name}_by_district.csv",
            index=False, encoding="utf-8-sig"
        )

    # 서울 성별
    if gender_counts:
        pd.DataFrame(sorted(gender_counts.items(), key=lambda x: -x[1]),
                     columns=["성별", "이용건수"]).to_csv(
            OUT_DIR / f"{city_name}_by_gender.csv",
            index=False, encoding="utf-8-sig"
        )

    # 서울 이용자종류
    if usertype_counts:
        pd.DataFrame(sorted(usertype_counts.items(), key=lambda x: -x[1]),
                     columns=["이용자종류", "이용건수"]).to_csv(
            OUT_DIR / f"{city_name}_by_usertype.csv",
            index=False, encoding="utf-8-sig"
        )

    # 세종 환승
    if transfer_counts:
        pd.DataFrame(sorted(transfer_counts.items(), key=lambda x: -x[1]),
                     columns=["환승여부", "이용건수"]).to_csv(
            OUT_DIR / f"{city_name}_by_transfer.csv",
            index=False, encoding="utf-8-sig"
        )

    print(f"=== {city_name} 완료 → {OUT_DIR}/{city_name}_*.csv ===")
    return summary


if __name__ == "__main__":
    all_summary = []
    for city, path in CITY_FILES.items():
        if not Path(path).exists():
            print(f"[건너뜀] {city}: 파일 없음 → {path}")
            continue
        all_summary.append(aggregate_city(city, path))

    # 4개 도시 합친 마스터 요약
    if all_summary:
        pd.DataFrame(all_summary).to_csv(
            OUT_DIR / "all_cities_summary.csv",
            index=False, encoding="utf-8-sig"
        )
        print(f"\n✅ 끝! 결과: {OUT_DIR}/all_cities_summary.csv")
