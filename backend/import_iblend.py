"""Download, validate, and transform the public I-BLEND dataset.

The raw Figshare archives are intentionally kept outside version control.  This
script verifies their published MD5 checksums and writes a compact, hourly,
traceable dataset that the competition prototype can load directly.

The default window (2017-10-04 through 2017-10-22) is the longest convenient
full-day slice inside a high-completeness run shared by all seven building
energy and occupancy series.  Missing readings are never converted to zero.
Hourly energy is estimated from the mean measured power only when at least 90%
of the expected minute readings are present.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_RAW_DIR = BASE_DIR / "data" / "raw" / "iblend"
DEFAULT_OUTPUT_DIR = BASE_DIR / "data" / "iblend"
SOURCE_TIMEZONE = "Asia/Kolkata"
DEFAULT_START = "2017-10-04"
DEFAULT_END_EXCLUSIVE = "2017-10-23"
DEFAULT_DEMO_DATE = "2017-10-12"
MIN_ENERGY_COVERAGE = 0.90
MIN_OCCUPANCY_COVERAGE = 5 / 6

FIGSHARE_COLLECTION_URL = (
    "https://springernature.figshare.com/collections/"
    "I-BLEND_a_campus_scale_commercial_and_residential_buildings_"
    "electrical_energy_dataset/3893581"
)
PAPER_URL = "https://www.nature.com/articles/sdata201915"
MEE_FACTOR_URL = (
    "https://www.mee.gov.cn/xxgk2018/xxgk/xxgk01/"
    "202412/t20241226_1099413.html"
)

ARCHIVES = {
    "energy": {
        "filename": "energy_dataset.zip",
        "file_id": 10797959,
        "size_bytes": 589_226_996,
        "md5": "754d5c8549fd4907a7566b3b82c849ca",
        "article_doi": "10.6084/m9.figshare.6007637.v1",
    },
    "occupancy": {
        "filename": "IIITD_occupancy_dataset.zip",
        "file_id": 10797971,
        "size_bytes": 4_364_867,
        "md5": "13902a20d9405f2fad95bd18a08a0803",
        "article_doi": "10.6084/m9.figshare.6007652.v1",
    },
    "calendar": {
        "filename": "iiitd_calender_schedule.zip",
        "file_id": 10797956,
        "size_bytes": 8_206,
        "md5": "efdcc0a64ea1e412447c89a251e42a9a",
        "article_doi": "10.6084/m9.figshare.6007634.v1",
    },
}

ENERGY_SOURCE_COLUMNS = {
    "Academic": "B001",
    "Lecture": "B002",
    "Library": "B003",
    "Facilities": "B004",
    "Mess": "B005",
    "Boys_dormitory": "B006",
    "Girls_dormitory": "B007",
}

OCCUPANCY_SOURCE_FILES = {
    "ACB.csv": "B001",
    "LCB.csv": "B002",
    "LB.csv": "B003",
    "SRB.csv": "B004",
    "DB.csv": "B005",
    "BH.csv": "B006",
    "GH.csv": "B007",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--start", default=DEFAULT_START, help="Local start date (inclusive).")
    parser.add_argument(
        "--end",
        default=DEFAULT_END_EXCLUSIVE,
        help="Local end date (exclusive).",
    )
    parser.add_argument(
        "--demo-date",
        default=DEFAULT_DEMO_DATE,
        help="Default full-day view used by the prototype (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download missing raw archives from the published Figshare file URLs.",
    )
    parser.add_argument("--energy-zip", type=Path)
    parser.add_argument("--occupancy-zip", type=Path)
    parser.add_argument("--calendar-zip", type=Path)
    return parser.parse_args()


def md5sum(path: Path) -> str:
    digest = hashlib.md5()  # noqa: S324 - required to verify the publisher checksum.
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_archive(path: Path, file_id: int) -> None:
    """Stream a Figshare archive to disk without loading it into memory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".part")
    request = urllib.request.Request(
        f"https://ndownloader.figshare.com/files/{file_id}",
        headers={"User-Agent": "CampusCarbon-Twin/1.0"},
    )
    with urllib.request.urlopen(request, timeout=60) as response, temporary_path.open("wb") as output:
        shutil.copyfileobj(response, output, length=1024 * 1024)
    temporary_path.replace(path)


def resolve_archive(
    kind: str,
    explicit_path: Path | None,
    raw_dir: Path,
    allow_download: bool,
) -> tuple[Path, dict]:
    metadata = ARCHIVES[kind]
    path = explicit_path or raw_dir / metadata["filename"]
    path = path.expanduser().resolve()
    if not path.exists():
        if not allow_download:
            raise FileNotFoundError(
                f"Missing {kind} archive: {path}. Re-run with --download or pass its path explicitly."
            )
        print(f"Downloading {metadata['filename']} ...")
        download_archive(path, int(metadata["file_id"]))

    actual_size = path.stat().st_size
    actual_md5 = md5sum(path)
    if actual_size != metadata["size_bytes"] or actual_md5 != metadata["md5"]:
        raise ValueError(
            f"Source verification failed for {path.name}: "
            f"size={actual_size}, md5={actual_md5}."
        )
    return path, {
        **metadata,
        "verified_size_bytes": actual_size,
        "verified_md5": actual_md5,
        "license": "CC0 1.0",
    }


def local_bounds(start_text: str, end_text: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    start = pd.Timestamp(start_text)
    end = pd.Timestamp(end_text)
    if start.tzinfo is not None or end.tzinfo is not None:
        raise ValueError("--start and --end must be local calendar values without a timezone suffix.")
    if start >= end:
        raise ValueError("--end must be later than --start.")
    if start != start.normalize() or end != end.normalize():
        raise ValueError("The competition dataset window must start and end at local midnight.")
    return start, end


def unix_bounds(start: pd.Timestamp, end: pd.Timestamp) -> tuple[int, int]:
    start_epoch = int(start.tz_localize(SOURCE_TIMEZONE).tz_convert("UTC").timestamp())
    end_epoch = int(end.tz_localize(SOURCE_TIMEZONE).tz_convert("UTC").timestamp())
    return start_epoch, end_epoch


def zip_member(zip_file: ZipFile, suffix: str) -> str:
    matches = [name for name in zip_file.namelist() if name.endswith(suffix) and "__MACOSX" not in name]
    if len(matches) != 1:
        raise ValueError(f"Expected one ZIP member ending in {suffix!r}, found {matches!r}.")
    return matches[0]


def read_energy_window(
    archive_path: Path,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    start_epoch, end_epoch = unix_bounds(start, end)
    raw_columns = [
        "timestamp",
        "Academic",
        "Boys_main",
        "Boys_backup",
        "Facilities",
        "Girls_main",
        "Girls_backup",
        "Lecture",
        "Library",
        "Mess",
    ]
    selected_chunks: list[pd.DataFrame] = []
    with ZipFile(archive_path) as archive:
        member = zip_member(archive, "all_buildings_power.csv")
        with archive.open(member) as stream:
            for chunk in pd.read_csv(
                stream,
                usecols=raw_columns,
                na_values=["NA"],
                chunksize=250_000,
            ):
                timestamps = pd.to_numeric(chunk["timestamp"], errors="coerce")
                mask = timestamps.ge(start_epoch) & timestamps.lt(end_epoch)
                if mask.any():
                    selected_chunks.append(chunk.loc[mask].copy())

    if not selected_chunks:
        raise ValueError("No I-BLEND energy rows exist in the selected time window.")
    raw = pd.concat(selected_chunks, ignore_index=True)
    if raw["timestamp"].duplicated().any():
        raise ValueError("Duplicate minute timestamps found in selected I-BLEND energy data.")

    # Dormitories have separate mains and UPS meters; both are required for a
    # valid aggregate minute so a missing channel cannot silently become zero.
    raw["Boys_dormitory"] = raw[["Boys_main", "Boys_backup"]].sum(axis=1, min_count=2)
    raw["Girls_dormitory"] = raw[["Girls_main", "Girls_backup"]].sum(axis=1, min_count=2)
    power = raw[["timestamp", *ENERGY_SOURCE_COLUMNS]].rename(columns=ENERGY_SOURCE_COLUMNS)
    power["timestamp"] = (
        pd.to_datetime(power["timestamp"], unit="s", utc=True)
        .dt.tz_convert(SOURCE_TIMEZONE)
        .dt.tz_localize(None)
    )
    power = power.set_index("timestamp").sort_index()

    expected_hours = pd.date_range(start, end, freq="h", inclusive="left")
    sample_count = power.resample("h").count().reindex(expected_hours, fill_value=0)
    mean_power_kw = power.resample("h").mean().reindex(expected_hours) / 1000.0
    coverage = sample_count / 60.0
    invalid = coverage.lt(MIN_ENERGY_COVERAGE)
    if invalid.any().any():
        failed = [f"{column}:{int(invalid[column].sum())}" for column in invalid if invalid[column].any()]
        raise ValueError(
            "Selected window does not meet hourly energy coverage threshold; " + ", ".join(failed)
        )
    if mean_power_kw.lt(0).any().any():
        raise ValueError("Negative building power found after aggregation.")

    rows: list[pd.DataFrame] = []
    for building_id in ENERGY_SOURCE_COLUMNS.values():
        part = pd.DataFrame(
            {
                "timestamp": expected_hours,
                "building_id": building_id,
                # Mean kW over a one-hour bin is numerically equal to the
                # estimated kWh for that bin.
                "electricity_kwh": mean_power_kw[building_id].values,
                "power_kw": mean_power_kw[building_id].values,
                "energy_coverage_rate": coverage[building_id].values,
                "data_source": "iblend_measured",
            }
        )
        rows.append(part)
    result = pd.concat(rows, ignore_index=True).sort_values(["timestamp", "building_id"])
    result["electricity_kwh"] = result["electricity_kwh"].round(4)
    result["power_kw"] = result["power_kw"].round(4)
    result["energy_coverage_rate"] = result["energy_coverage_rate"].round(4)
    return result.reset_index(drop=True)


def read_occupancy_window(
    archive_path: Path,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> tuple[pd.DataFrame, dict[str, float]]:
    expected_hours = pd.date_range(start, end, freq="h", inclusive="left")
    rows: list[pd.DataFrame] = []
    normalization_p95: dict[str, float] = {}

    with ZipFile(archive_path) as archive:
        for filename, building_id in OCCUPANCY_SOURCE_FILES.items():
            member = zip_member(archive, filename)
            with archive.open(member) as stream:
                raw = pd.read_csv(stream, na_values=["NA"])
            required = {"timestamp", "occupancy_count"}
            if set(raw.columns) != required:
                raise ValueError(f"Unexpected occupancy schema in {filename}: {list(raw.columns)}")
            if raw["timestamp"].duplicated().any():
                raise ValueError(f"Duplicate occupancy timestamps found in {filename}.")
            if raw["occupancy_count"].isna().any() or raw["occupancy_count"].lt(0).any():
                raise ValueError(f"Invalid occupancy counts found in {filename}.")

            p95 = float(raw["occupancy_count"].quantile(0.95))
            if p95 <= 0:
                raise ValueError(f"Cannot normalize occupancy for {filename}; p95={p95}.")
            normalization_p95[building_id] = p95

            raw["timestamp"] = (
                pd.to_datetime(raw["timestamp"], unit="s", utc=True)
                .dt.tz_convert(SOURCE_TIMEZONE)
                .dt.tz_localize(None)
            )
            part = raw[(raw["timestamp"] >= start) & (raw["timestamp"] < end)].copy()
            hourly = part.set_index("timestamp")["occupancy_count"].resample("h").agg(["mean", "count"])
            hourly = hourly.reindex(expected_hours)
            coverage = hourly["count"].fillna(0) / 6.0
            invalid = coverage.lt(MIN_OCCUPANCY_COVERAGE)
            if invalid.any():
                raise ValueError(
                    f"Selected window has {int(invalid.sum())} low-coverage occupancy hours for {filename}."
                )

            # This is a relative Wi-Fi-device occupancy index, not a headcount
            # rate.  The distinction is retained in metadata and the UI.
            occupancy_index = (hourly["mean"] / p95).clip(lower=0, upper=1)
            rows.append(
                pd.DataFrame(
                    {
                        "timestamp": expected_hours,
                        "building_id": building_id,
                        "occupancy_count": hourly["mean"].round().astype(int).values,
                        "occupancy_rate": occupancy_index.round(4).values,
                        "occupancy_coverage_rate": coverage.round(4).values,
                        "data_source": "iblend_wifi_occupancy",
                    }
                )
            )

    result = pd.concat(rows, ignore_index=True).sort_values(["timestamp", "building_id"])
    return result.reset_index(drop=True), normalization_p95


def read_calendar_window(
    archive_path: Path,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    with ZipFile(archive_path) as archive:
        members = [
            name
            for name in archive.namelist()
            if "calender_year_" in name and name.endswith(".csv") and "__MACOSX" not in name
        ]
        if not members:
            raise ValueError("No calendar CSV files found in the published archive.")
        for member in members:
            with archive.open(member) as stream:
                frames.append(pd.read_csv(stream))

    calendar = pd.concat(frames, ignore_index=True)
    expected_columns = {"Date", "working_day", "activity"}
    if set(calendar.columns) != expected_columns:
        raise ValueError(f"Unexpected calendar schema: {list(calendar.columns)}")
    calendar["date"] = pd.to_datetime(calendar["Date"], errors="raise").dt.normalize()
    calendar = calendar[(calendar["date"] >= start) & (calendar["date"] < end)].copy()
    if calendar["date"].duplicated().any():
        raise ValueError("Duplicate dates found in the selected calendar window.")
    if not set(calendar["working_day"]).issubset({0, 1}):
        raise ValueError("Calendar working_day must contain only 0 or 1.")
    if not set(calendar["activity"]).issubset({"H", "L"}):
        raise ValueError("Calendar activity must contain only H or L.")
    expected_days = len(pd.date_range(start, end, freq="D", inclusive="left"))
    if len(calendar) != expected_days:
        raise ValueError(f"Expected {expected_days} calendar days, found {len(calendar)}.")
    calendar = calendar[["date", "working_day", "activity"]].sort_values("date")
    calendar["date"] = calendar["date"].dt.strftime("%Y-%m-%d")
    return calendar.reset_index(drop=True)


def build_buildings() -> pd.DataFrame:
    """Create paper-backed building metadata; unknown capacities stay blank."""
    definitions = [
        ("B001", "学术楼", "Academic Building", "academic", "学术楼", 61_308, 5, True, "08:00", "18:00", "教师办公室、服务器机房和研究实验室；论文称办公室多在 08:00-18:00 开放。"),
        ("B002", "教学楼", "Lecture Building", "lecture", "教学楼", 17_548, 3, True, "08:00", "17:30", "含 9 间教室；论文称工作日课程通常在 17:30 前结束。"),
        ("B003", "图书馆", "Library Building", "library", "图书馆", 26_401, 4, True, "00:00", "23:59", "开放阅读区 24 小时开放，图书馆主体通常 08:30 至午夜开放。"),
        ("B004", "设施楼", "Facilities Building", "facility", "设施楼", 9_769, 3, False, "", "", "含行政办公室和配电室；论文明确该楼无集中式 HVAC。"),
        ("B005", "餐饮楼", "Dining Building", "dining", "食堂", 50_191, 4, True, "00:00", "23:59", "含 24 小时开放的咖啡厅、餐厅、机房和健身空间。"),
        ("B006", "男生宿舍", "Boys Dormitory", "dormitory", "宿舍", 72_745, 6, True, "00:00", "23:59", "男生宿舍；主供电和 UPS 供电在导入时合并。"),
        ("B007", "女生宿舍", "Girls Dormitory", "dormitory", "宿舍", 38_126, 4, True, "00:00", "23:59", "女生宿舍；主供电和 UPS 供电在导入时合并。"),
    ]
    rows = []
    for (
        building_id,
        name,
        source_name,
        building_type,
        type_cn,
        area_ft2,
        floors,
        has_hvac,
        open_time,
        close_time,
        description,
    ) in definitions:
        rows.append(
            {
                "building_id": building_id,
                "name": name,
                "source_name": source_name,
                "type": building_type,
                "type_cn": type_cn,
                "area_m2": round(area_ft2 * 0.09290304, 1),
                "area_ft2": area_ft2,
                "floors": floors,
                "open_time": open_time,
                "close_time": close_time,
                "capacity": None,
                "has_hvac": has_hvac,
                "has_ev_charger": False,
                "description": description,
                "metadata_source": "Rashid et al. (2019), Table 2 and Building characteristics",
            }
        )
    return pd.DataFrame(rows)


def build_emission_factors() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "factor_id": "EF_HUNAN_2022",
                "region": "湖南",
                "year": 2022,
                "factor_kg_per_kwh": 0.4900,
                "source": "生态环境部、国家统计局",
                "source_url": MEE_FACTOR_URL,
                "calculation_scope": "湖南校园迁移情景",
                "note": "用于将 I-BLEND 实测用电换算为湖南校园情景碳排，不代表 IIIT-D 在 2017 年的真实碳排。",
            },
            {
                "factor_id": "EF_CN_2022",
                "region": "全国",
                "year": 2022,
                "factor_kg_per_kwh": 0.5366,
                "source": "生态环境部、国家统计局",
                "source_url": MEE_FACTOR_URL,
                "calculation_scope": "中国校园迁移情景",
                "note": "用于跨地区原型比较，不代表 IIIT-D 在 2017 年的真实碳排。",
            },
        ]
    )


def build_scenarios() -> pd.DataFrame:
    common_note = "节电比例为原型情景参数，尚未通过现场控制实验验证。"
    return pd.DataFrame(
        [
            ("S001", "教学楼课后空调与照明分区关闭", "lecture", 0.08, "低", "中", "适用于课程结束后的低占用时段。"),
            ("S002", "图书馆低占用区域分区照明", "library", 0.06, "低", "低", "保留主要阅读区照度，仅优化低占用区域。"),
            ("S003", "餐饮楼非用餐时段待机优化", "dining", 0.10, "低", "中", "适用于非用餐高峰的厨房和公共区域设备。"),
            ("S004", "宿舍可延后负荷错峰", "dormitory", 0.05, "中", "中", "只针对洗衣等可延后负荷，不控制基本生活用电。"),
            ("S005", "设施楼非工作时段负荷巡检", "facility", 0.05, "低", "低", "适用于行政办公区照明与独立空调待机检查。"),
            ("S006", "学术楼办公与实验室待机优化", "academic", 0.06, "低", "中", "不影响服务器和实验连续负荷，仅优化可关闭设备。"),
        ],
        columns=[
            "scenario_id",
            "name",
            "target_type",
            "default_reduction_rate",
            "comfort_impact",
            "risk_level",
            "applicability",
        ],
    ).assign(assumption_note=common_note)


def write_csv_atomic(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    frame.to_csv(temporary_path, index=False, encoding="utf-8-sig")
    temporary_path.replace(path)


def write_json_atomic(payload: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(path)


def building_quality(
    energy: pd.DataFrame,
    occupancy: pd.DataFrame,
    normalization_p95: dict[str, float],
) -> list[dict]:
    rows = []
    for building_id in sorted(energy["building_id"].unique()):
        e = energy[energy["building_id"] == building_id]
        o = occupancy[occupancy["building_id"] == building_id]
        rows.append(
            {
                "building_id": building_id,
                "hourly_rows": int(len(e)),
                "energy_coverage_min": round(float(e["energy_coverage_rate"].min()), 4),
                "energy_coverage_mean": round(float(e["energy_coverage_rate"].mean()), 4),
                "electricity_kwh_min": round(float(e["electricity_kwh"].min()), 4),
                "electricity_kwh_max": round(float(e["electricity_kwh"].max()), 4),
                "occupancy_coverage_min": round(float(o["occupancy_coverage_rate"].min()), 4),
                "occupancy_coverage_mean": round(float(o["occupancy_coverage_rate"].mean()), 4),
                "occupancy_normalization_p95": normalization_p95[building_id],
            }
        )
    return rows


def main() -> None:
    args = parse_args()
    start, end = local_bounds(args.start, args.end)
    try:
        demo_date = pd.Timestamp(datetime.strptime(args.demo_date, "%Y-%m-%d"))
    except ValueError:
        raise ValueError("--demo-date must use YYYY-MM-DD format.") from None
    if not start <= demo_date < end:
        raise ValueError("--demo-date must fall inside the selected processing window.")
    raw_dir = args.raw_dir.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()

    energy_zip, energy_source = resolve_archive("energy", args.energy_zip, raw_dir, args.download)
    occupancy_zip, occupancy_source = resolve_archive(
        "occupancy", args.occupancy_zip, raw_dir, args.download
    )
    calendar_zip, calendar_source = resolve_archive(
        "calendar", args.calendar_zip, raw_dir, args.download
    )

    energy = read_energy_window(energy_zip, start, end)
    occupancy, normalization_p95 = read_occupancy_window(occupancy_zip, start, end)
    calendar = read_calendar_window(calendar_zip, start, end)
    buildings = build_buildings()
    factors = build_emission_factors()
    scenarios = build_scenarios()

    expected_hours = len(pd.date_range(start, end, freq="h", inclusive="left"))
    expected_rows = expected_hours * len(buildings)
    if len(energy) != expected_rows or len(occupancy) != expected_rows:
        raise ValueError(
            f"Processed row count mismatch: expected={expected_rows}, "
            f"energy={len(energy)}, occupancy={len(occupancy)}."
        )
    key = ["timestamp", "building_id"]
    if energy.duplicated(key).any() or occupancy.duplicated(key).any():
        raise ValueError("Processed timestamp/building_id keys must be unique.")
    if energy[key].merge(occupancy[key], on=key, how="outer", indicator=True)["_merge"].ne("both").any():
        raise ValueError("Processed energy and occupancy keys do not align one-to-one.")

    quality_by_building = building_quality(energy, occupancy, normalization_p95)
    quality_report = {
        "status": "pass",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "window": {
            "start_local": start.strftime("%Y-%m-%d 00:00:00"),
            "end_local_exclusive": end.strftime("%Y-%m-%d 00:00:00"),
            "timezone": SOURCE_TIMEZONE,
            "hours": expected_hours,
        },
        "grain": "one row per local hour and building",
        "row_counts": {
            "buildings": int(len(buildings)),
            "energy_hourly": int(len(energy)),
            "occupancy_hourly": int(len(occupancy)),
            "calendar_days": int(len(calendar)),
        },
        "checks": {
            "energy_required_coverage": MIN_ENERGY_COVERAGE,
            "occupancy_required_coverage": round(MIN_OCCUPANCY_COVERAGE, 4),
            "duplicate_energy_keys": int(energy.duplicated(key).sum()),
            "duplicate_occupancy_keys": int(occupancy.duplicated(key).sum()),
            "energy_null_values": int(energy.isna().sum().sum()),
            "occupancy_null_values": int(occupancy.isna().sum().sum()),
            "negative_energy_values": int(energy["electricity_kwh"].lt(0).sum()),
            "occupancy_index_out_of_range": int(
                (~occupancy["occupancy_rate"].between(0, 1)).sum()
            ),
        },
        "by_building": quality_by_building,
    }

    default_factor = factors.loc[factors["factor_id"] == "EF_HUNAN_2022"].iloc[0]
    metadata = {
        "dataset_id": "iblend_2017_high_completeness_v1",
        "dataset_name": "I-BLEND 公开校园实测数据（小时级公开实测验证子集）",
        "data_status": "public_measured",
        "is_prototype_data": True,
        "source_campus": "Indraprastha Institute of Information Technology Delhi (IIIT-D)",
        "source_location": "Delhi, India",
        "collection_doi": "10.6084/m9.figshare.c.3893581.v1",
        "collection_url": FIGSHARE_COLLECTION_URL,
        "paper_doi": "10.1038/sdata.2019.15",
        "paper_url": PAPER_URL,
        "data_license": "CC0 1.0",
        "paper_license": "CC BY 4.0",
        "source_timezone": SOURCE_TIMEZONE,
        "default_demo_date": demo_date.strftime("%Y-%m-%d"),
        "default_demo_date_reason": (
            "Selected high-activity day with complete source coverage and a small, "
            "reviewable set of rule-anomaly examples."
        ),
        "processed_window": quality_report["window"],
        "processing": {
            "energy": "1-minute measured power aggregated to hourly mean kW; kWh = mean kW × 1 hour.",
            "dormitories": "Mains and UPS power are summed only when both readings exist.",
            "occupancy": "10-minute Wi-Fi device counts averaged hourly and normalized by each building's full-series p95.",
            "missing_data": "Hours below source coverage thresholds fail import; missing readings are never filled with zero.",
        },
        "display_terms": {
            "date": "原型数据日",
            "occupancy_rate": "相对占用指数",
            "carbon": "湖南校园迁移情景碳排",
        },
        "carbon_conversion": {
            "kind": "scenario_not_source_measurement",
            "factor_id": default_factor["factor_id"],
            "factor_kg_per_kwh": float(default_factor["factor_kg_per_kwh"]),
            "factor_region": default_factor["region"],
            "factor_year": int(default_factor["year"]),
            "source_url": default_factor["source_url"],
            "warning": default_factor["note"],
        },
        "limitations": [
            "数据来自印度 IIIT-D，不能表述为参赛学校的现场实测数据。",
            "Wi-Fi 连接设备数会受一人多设备和未连接 Wi-Fi 影响，不等于真实人数。",
            "小时用电由分钟级功率积分近似得到；入选小时仍可能有不超过 10% 的原始读数缺失。",
            "策略节电比例是原型参数，未经过真实设备控制实验验证。",
        ],
        "raw_archives": {
            "energy": energy_source,
            "occupancy": occupancy_source,
            "calendar": calendar_source,
        },
        "quality_report": "data_quality.json",
    }

    write_csv_atomic(buildings, output_dir / "building.csv")
    write_csv_atomic(energy, output_dir / "energy_hourly.csv")
    write_csv_atomic(occupancy, output_dir / "occupancy_hourly.csv")
    write_csv_atomic(calendar, output_dir / "calendar.csv")
    write_csv_atomic(factors, output_dir / "emission_factor.csv")
    write_csv_atomic(scenarios, output_dir / "scenario.csv")
    write_json_atomic(metadata, output_dir / "dataset_metadata.json")
    write_json_atomic(quality_report, output_dir / "data_quality.json")

    print(f"I-BLEND processed dataset written to {output_dir}")
    print(
        f"Rows: energy={len(energy)}, occupancy={len(occupancy)}, "
        f"buildings={len(buildings)}, hours={expected_hours}"
    )


if __name__ == "__main__":
    main()
