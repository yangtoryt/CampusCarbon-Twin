"""FastAPI backend for the CampusCarbon Twin competition prototype.

The API defaults to the processed I-BLEND dataset when it is present and falls
back to the legacy mock CSV files only for development.  Public measured energy
and Wi-Fi-derived occupancy are kept distinct from the Hunan carbon-factor
scenario used for the prototype's migration demonstration.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field


BASE_DIR = Path(__file__).resolve().parent
LEGACY_DATA_DIR = BASE_DIR / "data"
IBLEND_DATA_DIR = LEGACY_DATA_DIR / "iblend"
DEFAULT_FACTOR_ID = "EF_HUNAN_2022"
MAX_QUERY_DAYS = 31


def allowed_origins() -> list[str]:
    configured = os.getenv("CAMPUSCARBON_ALLOWED_ORIGINS", "")
    if configured.strip():
        return [origin.strip() for origin in configured.split(",") if origin.strip()]
    return ["http://127.0.0.1:5173", "http://localhost:5173"]


app = FastAPI(
    title="CampusCarbon Twin API",
    description="人流感知的校园碳数字孪生与用能调度优化平台 API",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def ok(data: Any) -> dict[str, Any]:
    return {"code": 0, "message": "success", "data": data}


def active_data_dir() -> Path:
    configured = os.getenv("CAMPUSCARBON_DATA_DIR")
    if configured:
        path = Path(configured).expanduser().resolve()
        if not path.is_dir():
            raise RuntimeError(f"CAMPUSCARBON_DATA_DIR is not a directory: {path}")
        return path
    if (IBLEND_DATA_DIR / "dataset_metadata.json").exists():
        return IBLEND_DATA_DIR
    return LEGACY_DATA_DIR


def read_csv(data_dir: Path, name: str) -> pd.DataFrame:
    path = data_dir / name
    if not path.exists():
        raise HTTPException(status_code=500, detail=f"Missing data file: {path}")
    return pd.read_csv(path, encoding="utf-8-sig")


def read_metadata(data_dir: Path) -> dict[str, Any]:
    path = data_dir / "dataset_metadata.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "dataset_id": "legacy_mock",
        "dataset_name": "本地模拟测试数据",
        "data_status": "mock",
        "is_prototype_data": True,
        "display_terms": {
            "date": "原型数据日",
            "occupancy_rate": "模拟占用率",
            "carbon": "情景碳排",
        },
        "limitations": ["该数据仅用于功能测试，不可作为真实验证证据。"],
    }


def read_quality_summary(data_dir: Path, metadata: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Return the public, non-sensitive subset of the generated quality report."""
    report_name = metadata.get("quality_report")
    if not report_name:
        return None

    data_root = data_dir.resolve()
    report_path = (data_root / str(report_name)).resolve()
    try:
        report_path.relative_to(data_root)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="Invalid quality report path") from exc
    if not report_path.exists():
        return None

    payload = json.loads(report_path.read_text(encoding="utf-8"))
    allowed_checks = {
        "duplicate_energy_keys",
        "duplicate_occupancy_keys",
        "energy_null_values",
        "occupancy_null_values",
        "negative_energy_values",
        "occupancy_index_out_of_range",
    }
    checks = payload.get("checks", {})
    return {
        "status": payload.get("status", "unknown"),
        "window": payload.get("window", {}),
        "row_counts": payload.get("row_counts", {}),
        "checks": {key: checks[key] for key in allowed_checks if key in checks},
    }


def archive_integrity_summary(metadata: dict[str, Any]) -> dict[str, Any]:
    archives = metadata.get("raw_archives", {})
    verified_count = 0
    for archive in archives.values():
        size_matches = archive.get("size_bytes") == archive.get("verified_size_bytes")
        expected_md5 = str(archive.get("md5", "")).lower()
        verified_md5 = str(archive.get("verified_md5", "")).lower()
        if size_matches and expected_md5 and expected_md5 == verified_md5:
            verified_count += 1
    return {
        "archive_count": len(archives),
        "verified_count": verified_count,
        "status": "pass" if archives and verified_count == len(archives) else "unknown",
    }


def require_columns(frame: pd.DataFrame, name: str, columns: set[str]) -> None:
    missing = sorted(columns - set(frame.columns))
    if missing:
        raise HTTPException(status_code=500, detail=f"{name} missing columns: {missing}")


@lru_cache(maxsize=1)
def load_data() -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    float,
    dict[str, Any],
]:
    data_dir = active_data_dir()
    buildings = read_csv(data_dir, "building.csv")
    energy = read_csv(data_dir, "energy_hourly.csv")
    occupancy = read_csv(data_dir, "occupancy_hourly.csv")
    factors = read_csv(data_dir, "emission_factor.csv")
    scenarios = read_csv(data_dir, "scenario.csv")
    metadata = read_metadata(data_dir)

    require_columns(
        buildings,
        "building.csv",
        {"building_id", "name", "type", "type_cn", "area_m2", "floors", "description"},
    )
    require_columns(
        energy,
        "energy_hourly.csv",
        {"timestamp", "building_id", "electricity_kwh", "power_kw", "data_source"},
    )
    require_columns(
        occupancy,
        "occupancy_hourly.csv",
        {"timestamp", "building_id", "occupancy_count", "occupancy_rate", "data_source"},
    )
    require_columns(
        factors,
        "emission_factor.csv",
        {"factor_id", "factor_kg_per_kwh", "region", "year", "source"},
    )
    require_columns(
        scenarios,
        "scenario.csv",
        {"scenario_id", "name", "target_type", "default_reduction_rate"},
    )

    energy["timestamp"] = pd.to_datetime(energy["timestamp"], errors="raise")
    occupancy["timestamp"] = pd.to_datetime(occupancy["timestamp"], errors="raise")
    key = ["timestamp", "building_id"]
    if energy.duplicated(key).any() or occupancy.duplicated(key).any():
        raise HTTPException(status_code=500, detail="Dataset contains duplicate timestamp/building keys")
    if energy["electricity_kwh"].isna().any() or energy["electricity_kwh"].lt(0).any():
        raise HTTPException(status_code=500, detail="Dataset contains invalid hourly electricity values")
    if occupancy["occupancy_rate"].isna().any() or not occupancy["occupancy_rate"].between(0, 1).all():
        raise HTTPException(status_code=500, detail="Dataset contains invalid occupancy index values")

    preferred_factor_id = (
        metadata.get("carbon_conversion", {}).get("factor_id") or DEFAULT_FACTOR_ID
    )
    factor_row = factors[factors["factor_id"] == preferred_factor_id]
    if factor_row.empty:
        raise HTTPException(
            status_code=500,
            detail=f"Configured emission factor not found: {preferred_factor_id}",
        )
    factor = float(factor_row.iloc[0]["factor_kg_per_kwh"])
    if factor <= 0:
        raise HTTPException(status_code=500, detail="Emission factor must be positive")

    return buildings, energy, occupancy, factors, scenarios, factor, metadata


def merged_timeseries() -> pd.DataFrame:
    buildings, energy, occupancy, _, _, factor, _ = load_data()
    occupancy_columns = [
        "timestamp",
        "building_id",
        "occupancy_count",
        "occupancy_rate",
        "data_source",
    ]
    if "occupancy_coverage_rate" in occupancy.columns:
        occupancy_columns.append("occupancy_coverage_rate")
    building_columns = [
        "building_id",
        "name",
        "type",
        "type_cn",
        "area_m2",
        "capacity",
        "open_time",
        "close_time",
    ]
    building_columns = [column for column in building_columns if column in buildings.columns]
    frame = energy.merge(occupancy[occupancy_columns], on=["timestamp", "building_id"], how="inner")
    frame = frame.merge(buildings[building_columns], on="building_id", how="left")
    if len(frame) != len(energy):
        raise HTTPException(status_code=500, detail="Energy and occupancy rows do not align one-to-one")
    frame["co2_kg"] = frame["electricity_kwh"] * factor
    if "energy_coverage_rate" not in frame.columns:
        frame["energy_coverage_rate"] = 1.0
    if "occupancy_coverage_rate" not in frame.columns:
        frame["occupancy_coverage_rate"] = 1.0
    return frame


def data_bounds(frame: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp]:
    return pd.Timestamp(frame["timestamp"].min()), pd.Timestamp(frame["timestamp"].max())


def default_demo_date(frame: pd.DataFrame) -> pd.Timestamp:
    """Return the documented demo date, never the computer's current date."""
    _, _, _, _, _, _, metadata = load_data()
    configured = metadata.get("default_demo_date")
    day = pd.Timestamp(configured).normalize() if configured else pd.Timestamp(frame["timestamp"].max()).normalize()
    minimum, maximum = data_bounds(frame)
    if day < minimum.normalize() or day > maximum.normalize():
        raise HTTPException(status_code=500, detail="default_demo_date is outside dataset bounds")
    return day


def parse_date_parameter(value: Optional[str], frame: pd.DataFrame) -> pd.Timestamp:
    if value is None:
        return default_demo_date(frame)
    try:
        parsed = pd.Timestamp(datetime.strptime(value, "%Y-%m-%d"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="date must use YYYY-MM-DD format") from None
    minimum, maximum = data_bounds(frame)
    if parsed < minimum.normalize() or parsed > maximum.normalize():
        raise HTTPException(
            status_code=422,
            detail=(
                f"date outside dataset range: {minimum:%Y-%m-%d} to {maximum:%Y-%m-%d}"
            ),
        )
    return parsed.normalize()


def parse_local_timestamp(value: str, field_name: str) -> pd.Timestamp:
    try:
        parsed = pd.Timestamp(value)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail=f"{field_name} is not a valid timestamp") from None
    if parsed.tzinfo is not None:
        raise HTTPException(
            status_code=422,
            detail=f"{field_name} must be a local dataset timestamp without a timezone suffix",
        )
    return parsed


def validate_period(
    start: pd.Timestamp,
    end: pd.Timestamp,
    frame: pd.DataFrame,
    max_days: int = MAX_QUERY_DAYS,
) -> None:
    if start >= end:
        raise HTTPException(status_code=422, detail="start_time must be earlier than end_time")
    if end - start > pd.Timedelta(days=max_days):
        raise HTTPException(status_code=422, detail=f"time range cannot exceed {max_days} days")
    minimum, maximum = data_bounds(frame)
    maximum_exclusive = maximum + pd.Timedelta(hours=1)
    if start < minimum or end > maximum_exclusive:
        raise HTTPException(
            status_code=422,
            detail=(
                "time range outside dataset bounds: "
                f"{minimum:%Y-%m-%d %H:%M:%S} to {maximum_exclusive:%Y-%m-%d %H:%M:%S}"
            ),
        )


def resolve_date_window(
    start_date: Optional[str],
    end_date: Optional[str],
    frame: pd.DataFrame,
    max_days: int = MAX_QUERY_DAYS,
) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Resolve an inclusive date range to a validated half-open timestamp window."""
    minimum, maximum = data_bounds(frame)
    start = parse_date_parameter(start_date, frame) if start_date else minimum.normalize()
    end_inclusive = parse_date_parameter(end_date, frame) if end_date else maximum.normalize()
    end_exclusive = end_inclusive + pd.Timedelta(days=1)
    validate_period(start, end_exclusive, frame, max_days=max_days)
    return start, end_exclusive


def safe_correlation(left: pd.Series, right: pd.Series) -> Optional[float]:
    """Return a finite Pearson correlation or None when variation is insufficient."""
    pairs = pd.DataFrame({"left": left, "right": right}).dropna()
    if len(pairs) < 3 or pairs["left"].nunique() < 2 or pairs["right"].nunique() < 2:
        return None
    value = float(pairs["left"].corr(pairs["right"]))
    return round(value, 4) if np.isfinite(value) else None


def public_dataset_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "dataset_id",
        "dataset_name",
        "data_status",
        "is_prototype_data",
        "source_campus",
        "source_location",
        "collection_doi",
        "collection_url",
        "paper_doi",
        "paper_url",
        "data_license",
        "source_timezone",
        "default_demo_date",
        "default_demo_date_reason",
        "processed_window",
        "processing",
        "display_terms",
        "carbon_conversion",
        "limitations",
    ]
    return {key: metadata[key] for key in keys if key in metadata}


@app.get("/")
def root() -> dict[str, Any]:
    _, _, _, _, _, _, metadata = load_data()
    return ok(
        {
            "project": "CampusCarbon Twin",
            "name": "人流感知的校园碳数字孪生与用能调度优化平台",
            "status": "running",
            "dataset": metadata.get("dataset_name"),
            "docs": "/docs",
        }
    )


@app.get("/api/dataset")
def dataset() -> dict[str, Any]:
    _, _, _, _, _, _, metadata = load_data()
    public_metadata = public_dataset_metadata(metadata)
    quality = read_quality_summary(active_data_dir(), metadata)
    if quality:
        public_metadata["quality"] = quality
    public_metadata["archive_integrity"] = archive_integrity_summary(metadata)
    return ok(public_metadata)


@app.get("/api/overview")
def overview(date: Optional[str] = None) -> dict[str, Any]:
    frame = merged_timeseries()
    demo_day = parse_date_parameter(date, frame)
    day_frame = frame[
        (frame["timestamp"] >= demo_day)
        & (frame["timestamp"] < demo_day + pd.Timedelta(days=1))
    ]
    if day_frame.empty:
        raise HTTPException(status_code=404, detail="No data for selected date")

    total_kwh = float(day_frame["electricity_kwh"].sum())
    total_co2 = float(day_frame["co2_kg"].sum())
    campus_power = (
        day_frame.groupby("timestamp", as_index=False)["power_kw"].sum().sort_values("timestamp")
    )
    peak_row = campus_power.loc[campus_power["power_kw"].idxmax()]
    anomaly_frame = detect_anomalies_df(frame, demo_day)
    _, _, _, _, scenario_frame, _, metadata = load_data()

    # This is a transparent prototype assumption, not a measured saving.
    potential_rate = 0.045
    estimated_saving = total_kwh * potential_rate
    estimated_co2_reduction = total_co2 * potential_rate
    return ok(
        {
            "date": demo_day.strftime("%Y-%m-%d"),
            "date_label": metadata.get("display_terms", {}).get("date", "原型数据日"),
            "total_electricity_kwh": round(total_kwh, 2),
            "total_co2_kg": round(total_co2, 2),
            "total_co2_ton": round(total_co2 / 1000, 3),
            "peak_power_kw": round(float(peak_row["power_kw"]), 2),
            "peak_time": pd.Timestamp(peak_row["timestamp"]).strftime("%H:%M"),
            "anomaly_count": int(len(anomaly_frame)),
            "recommended_scenario_count": int(len(scenario_frame)),
            "estimated_saving_kwh": round(estimated_saving, 2),
            "estimated_co2_reduction_kg": round(estimated_co2_reduction, 2),
            "estimate_basis": "原型情景假设：当日用电降低 4.5%，尚未现场验证",
            "dataset": public_dataset_metadata(metadata),
        }
    )


@app.get("/api/buildings")
def buildings(date: Optional[str] = None) -> dict[str, Any]:
    frame = merged_timeseries()
    building_frame, _, _, _, _, _, metadata = load_data()
    demo_day = parse_date_parameter(date, frame)
    day_frame = frame[
        (frame["timestamp"] >= demo_day)
        & (frame["timestamp"] < demo_day + pd.Timedelta(days=1))
    ]
    anomaly_frame = detect_anomalies_df(frame, demo_day)

    results = []
    for _, building in building_frame.iterrows():
        part = day_frame[day_frame["building_id"] == building["building_id"]]
        today_kwh = float(part["electricity_kwh"].sum()) if not part.empty else 0.0
        today_co2 = float(part["co2_kg"].sum()) if not part.empty else 0.0
        occupancy_index = (
            float(part.sort_values("timestamp").iloc[-1]["occupancy_rate"])
            if not part.empty
            else 0.0
        )
        anomaly_count = (
            int((anomaly_frame["building_id"] == building["building_id"]).sum())
            if not anomaly_frame.empty
            else 0
        )
        results.append(
            {
                "building_id": building["building_id"],
                "name": building["name"],
                "source_name": building.get("source_name", building["name"]),
                "type": building["type"],
                "type_cn": building["type_cn"],
                "area_m2": float(building["area_m2"]),
                "data_date": demo_day.strftime("%Y-%m-%d"),
                "today_electricity_kwh": round(today_kwh, 2),
                "today_co2_kg": round(today_co2, 2),
                "current_occupancy_rate": round(occupancy_index, 4),
                "occupancy_label": metadata.get("display_terms", {}).get(
                    "occupancy_rate", "占用率"
                ),
                "status": "warning" if anomaly_count else "normal",
                "anomaly_count": anomaly_count,
            }
        )
    return ok(results)


@app.get("/api/buildings/{building_id}")
def building_detail(building_id: str, date: Optional[str] = None) -> dict[str, Any]:
    frame = merged_timeseries()
    building_frame, _, _, _, _, _, metadata = load_data()
    selected = building_frame[building_frame["building_id"] == building_id]
    if selected.empty:
        raise HTTPException(status_code=404, detail="building_id not found")
    building = selected.iloc[0]
    demo_day = parse_date_parameter(date, frame)
    day_frame = frame[
        (frame["building_id"] == building_id)
        & (frame["timestamp"] >= demo_day)
        & (frame["timestamp"] < demo_day + pd.Timedelta(days=1))
    ]
    if day_frame.empty:
        raise HTTPException(status_code=404, detail="No data for selected building/date")

    peak = day_frame.loc[day_frame["power_kw"].idxmax()]
    anomaly_frame = detect_anomalies_df(frame, demo_day)
    anomaly_count = (
        int((anomaly_frame["building_id"] == building_id).sum())
        if not anomaly_frame.empty
        else 0
    )
    capacity = None if pd.isna(building.get("capacity")) else int(building["capacity"])
    return ok(
        {
            "building_id": building["building_id"],
            "name": building["name"],
            "source_name": building.get("source_name", building["name"]),
            "type": building["type"],
            "type_cn": building["type_cn"],
            "area_m2": float(building["area_m2"]),
            "floors": int(building["floors"]),
            "open_time": building.get("open_time", ""),
            "close_time": building.get("close_time", ""),
            "capacity": capacity,
            "description": building["description"],
            "data_date": demo_day.strftime("%Y-%m-%d"),
            "today_electricity_kwh": round(float(day_frame["electricity_kwh"].sum()), 2),
            "today_co2_kg": round(float(day_frame["co2_kg"].sum()), 2),
            "peak_power_kw": round(float(peak["power_kw"]), 2),
            "peak_time": pd.Timestamp(peak["timestamp"]).strftime("%H:%M"),
            "avg_occupancy_rate": round(float(day_frame["occupancy_rate"].mean()), 4),
            "occupancy_label": metadata.get("display_terms", {}).get(
                "occupancy_rate", "占用率"
            ),
            "status": "warning" if anomaly_count else "normal",
            "anomaly_count": anomaly_count,
        }
    )


@app.get("/api/buildings/{building_id}/timeseries")
def building_timeseries(
    building_id: str,
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> dict[str, Any]:
    frame = merged_timeseries()
    if building_id not in set(frame["building_id"]):
        raise HTTPException(status_code=404, detail="building_id not found")

    start_ts = parse_local_timestamp(start, "start") if start else default_demo_date(frame)
    end_ts = parse_local_timestamp(end, "end") if end else start_ts + pd.Timedelta(days=1)
    validate_period(start_ts, end_ts, frame)
    part = frame[
        (frame["building_id"] == building_id)
        & (frame["timestamp"] >= start_ts)
        & (frame["timestamp"] < end_ts)
    ].sort_values("timestamp")
    series = [
        {
            "timestamp": pd.Timestamp(row["timestamp"]).strftime("%Y-%m-%d %H:%M:%S"),
            "electricity_kwh": round(float(row["electricity_kwh"]), 2),
            "power_kw": round(float(row["power_kw"]), 2),
            "co2_kg": round(float(row["co2_kg"]), 2),
            "occupancy_rate": round(float(row["occupancy_rate"]), 4),
            "occupancy_count": int(round(float(row["occupancy_count"]))),
            "energy_coverage_rate": round(float(row["energy_coverage_rate"]), 4),
            "occupancy_coverage_rate": round(float(row["occupancy_coverage_rate"]), 4),
        }
        for _, row in part.iterrows()
    ]
    return ok({"building_id": building_id, "start": str(start_ts), "end": str(end_ts), "series": series})


@app.get("/api/analytics/load-heatmap")
def load_heatmap(date: Optional[str] = None) -> dict[str, Any]:
    """Return one measured data day at building-by-hour grain for visual analysis."""
    frame = merged_timeseries()
    building_frame, _, _, _, _, _, metadata = load_data()
    demo_day = parse_date_parameter(date, frame)
    day_frame = frame[
        (frame["timestamp"] >= demo_day)
        & (frame["timestamp"] < demo_day + pd.Timedelta(days=1))
    ].copy()
    if day_frame.empty:
        raise HTTPException(status_code=404, detail="No data for selected date")

    day_frame["hour"] = day_frame["timestamp"].dt.hour
    hours = list(range(24))
    rows = []
    for _, building in building_frame.iterrows():
        part = day_frame[day_frame["building_id"] == building["building_id"]].set_index("hour")
        values = []
        for hour in hours:
            if hour not in part.index:
                values.append(
                    {
                        "hour": hour,
                        "electricity_kwh": None,
                        "co2_kg": None,
                        "occupancy_rate": None,
                    }
                )
                continue
            record = part.loc[hour]
            if isinstance(record, pd.DataFrame):
                record = record.iloc[0]
            values.append(
                {
                    "hour": hour,
                    "electricity_kwh": round(float(record["electricity_kwh"]), 2),
                    "co2_kg": round(float(record["co2_kg"]), 2),
                    "occupancy_rate": round(float(record["occupancy_rate"]), 4),
                }
            )
        rows.append(
            {
                "building_id": building["building_id"],
                "name": building["name"],
                "type_cn": building["type_cn"],
                "values": values,
            }
        )

    campus_hourly_frame = (
        day_frame.groupby("timestamp", as_index=False)
        .agg(
            electricity_kwh=("electricity_kwh", "sum"),
            co2_kg=("co2_kg", "sum"),
            power_kw=("power_kw", "sum"),
            occupancy_rate=("occupancy_rate", "mean"),
        )
        .sort_values("timestamp")
    )
    correlation = safe_correlation(
        campus_hourly_frame["electricity_kwh"], campus_hourly_frame["occupancy_rate"]
    )
    campus_hourly = [
        {
            "hour": int(pd.Timestamp(row["timestamp"]).hour),
            "electricity_kwh": round(float(row["electricity_kwh"]), 2),
            "co2_kg": round(float(row["co2_kg"]), 2),
            "power_kw": round(float(row["power_kw"]), 2),
            "occupancy_rate": round(float(row["occupancy_rate"]), 4),
        }
        for _, row in campus_hourly_frame.iterrows()
    ]
    minimum, maximum = data_bounds(frame)
    return ok(
        {
            "date": demo_day.strftime("%Y-%m-%d"),
            "date_label": metadata.get("display_terms", {}).get("date", "原型数据日"),
            "available_date_range": {
                "start": minimum.strftime("%Y-%m-%d"),
                "end": maximum.strftime("%Y-%m-%d"),
            },
            "hours": hours,
            "rows": rows,
            "campus_hourly": campus_hourly,
            "summary": {
                "total_electricity_kwh": round(float(day_frame["electricity_kwh"].sum()), 2),
                "total_co2_kg": round(float(day_frame["co2_kg"].sum()), 2),
                "peak_power_kw": round(float(campus_hourly_frame["power_kw"].max()), 2),
            },
            "occupancy_load_correlation": correlation,
            "correlation_sample_count": int(len(campus_hourly_frame)),
            "metric_definitions": {
                "electricity_kwh": "I-BLEND 智能电表小时用电",
                "co2_kg": "实测用电乘以湖南 2022 情景排放因子",
                "occupancy_rate": "由 Wi-Fi 连接设备数归一化得到的相对占用指数",
            },
        }
    )


@app.get("/api/analytics/efficiency")
def efficiency_benchmark() -> dict[str, Any]:
    """Compare buildings over the complete processed window using objective ratios."""
    frame = merged_timeseries().copy()
    building_frame, _, _, _, _, _, metadata = load_data()
    day_count = int(frame["timestamp"].dt.normalize().nunique())
    if day_count <= 0:
        raise HTTPException(status_code=500, detail="Dataset does not contain a complete day")

    anomaly_frames = []
    for day in sorted(frame["timestamp"].dt.normalize().unique()):
        detected = detect_anomalies_df(frame, pd.Timestamp(day))
        if not detected.empty:
            anomaly_frames.append(detected)
    if anomaly_frames:
        anomaly_counts = (
            pd.concat(anomaly_frames, ignore_index=True)
            .groupby("building_id")
            .size()
            .to_dict()
        )
    else:
        anomaly_counts = {}

    results = []
    for _, building in building_frame.iterrows():
        part = frame[frame["building_id"] == building["building_id"]].copy()
        area_m2 = float(building["area_m2"])
        total_kwh = float(part["electricity_kwh"].sum())
        total_co2_kg = float(part["co2_kg"].sum())
        average_daily_kwh = total_kwh / day_count
        results.append(
            {
                "building_id": building["building_id"],
                "name": building["name"],
                "type_cn": building["type_cn"],
                "area_m2": round(area_m2, 1),
                "total_electricity_kwh": round(total_kwh, 2),
                "average_daily_electricity_kwh": round(average_daily_kwh, 2),
                "daily_electricity_intensity_kwh_m2": round(average_daily_kwh / area_m2, 4),
                "daily_carbon_intensity_kg_m2": round(total_co2_kg / day_count / area_m2, 4),
                "peak_power_kw": round(float(part["power_kw"].max()), 2),
                "average_occupancy_rate": round(float(part["occupancy_rate"].mean()), 4),
                "occupancy_load_correlation": safe_correlation(
                    part["electricity_kwh"], part["occupancy_rate"]
                ),
                "anomaly_count": int(anomaly_counts.get(building["building_id"], 0)),
                "average_energy_coverage_rate": round(
                    float(part["energy_coverage_rate"].mean()), 4
                ),
            }
        )

    results.sort(key=lambda item: item["daily_electricity_intensity_kwh_m2"], reverse=True)
    median_intensity = float(
        np.median([item["daily_electricity_intensity_kwh_m2"] for item in results])
    )
    for rank, item in enumerate(results, start=1):
        item["intensity_rank"] = rank
        item["relative_to_median_pct"] = round(
            (item["daily_electricity_intensity_kwh_m2"] / median_intensity - 1) * 100, 1
        ) if median_intensity > 0 else None

    minimum, maximum = data_bounds(frame)
    total_kwh = float(frame["electricity_kwh"].sum())
    total_co2_kg = float(frame["co2_kg"].sum())
    return ok(
        {
            "window": {
                "start": minimum.strftime("%Y-%m-%d"),
                "end": maximum.strftime("%Y-%m-%d"),
                "days": day_count,
                "hours": int(frame["timestamp"].nunique()),
            },
            "summary": {
                "building_count": int(len(results)),
                "total_electricity_kwh": round(total_kwh, 2),
                "scenario_carbon_kg": round(total_co2_kg, 2),
                "median_daily_intensity_kwh_m2": round(median_intensity, 4),
                "highest_intensity_building": results[0]["name"] if results else None,
                "average_energy_coverage_rate": round(
                    float(frame["energy_coverage_rate"].mean()), 4
                ),
            },
            "buildings": results,
            "methodology": {
                "intensity": "统计窗口总用电 ÷ 数据日数 ÷ 建筑面积",
                "correlation": "建筑小时用电与相对占用指数的 Pearson 相关系数，仅描述同步关系，不代表因果",
                "ranking": "按日均单位面积用电从高到低排序，不等同于建筑能效等级认定",
                "carbon_warning": metadata.get("carbon_conversion", {}).get("warning"),
            },
        }
    )


@app.get("/api/scenarios")
def scenarios() -> dict[str, Any]:
    _, _, _, _, scenario_frame, _, _ = load_data()
    return ok(scenario_frame.where(pd.notna(scenario_frame), None).to_dict(orient="records"))


@app.get("/api/carbon/factors")
def carbon_factors() -> dict[str, Any]:
    """Expose traceable factor evidence without implying a formal inventory."""
    _, _, _, factors, _, _, metadata = load_data()
    active_factor_id = metadata.get("carbon_conversion", {}).get("factor_id", DEFAULT_FACTOR_ID)
    records = []
    for _, row in factors.iterrows():
        item = {key: (None if pd.isna(value) else value) for key, value in row.items()}
        item["year"] = int(item["year"])
        item["factor_kg_per_kwh"] = float(item["factor_kg_per_kwh"])
        item["is_active"] = item["factor_id"] == active_factor_id
        records.append(item)
    return ok(
        {
            "active_factor_id": active_factor_id,
            "factors": records,
            "formula": "情景碳排放量（kgCO₂）= 外购电力活动数据（kWh）× 电力排放因子（kgCO₂/kWh）",
            "inventory_boundary": "当前仅覆盖范围2外购电力迁移情景；未接入燃料、制冷剂、交通、采购等范围1和范围3活动数据。",
            "evidence_note": "因子来自官方公告，活动数据来自 I-BLEND；两者地域和年份不同，只能用于湖南校园迁移展示。",
            "dataset": public_dataset_metadata(metadata),
        }
    )


@app.get("/api/carbon/ledger")
def carbon_ledger(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> dict[str, Any]:
    """Return a reproducible Scope 2 electricity scenario ledger."""
    frame = merged_timeseries()
    start, end = resolve_date_window(start_date, end_date, frame)
    part = frame[(frame["timestamp"] >= start) & (frame["timestamp"] < end)].copy()
    if part.empty:
        raise HTTPException(status_code=404, detail="No data in selected ledger window")

    buildings, _, _, factors, _, _, metadata = load_data()
    active_factor_id = metadata.get("carbon_conversion", {}).get("factor_id", DEFAULT_FACTOR_ID)
    active_factor = factors[factors["factor_id"] == active_factor_id].iloc[0]
    part["date"] = part["timestamp"].dt.strftime("%Y-%m-%d")

    daily = (
        part.groupby("date", as_index=False)
        .agg(
            electricity_kwh=("electricity_kwh", "sum"),
            co2_kg=("co2_kg", "sum"),
            hourly_rows=("timestamp", "size"),
            energy_coverage_rate=("energy_coverage_rate", "mean"),
        )
        .sort_values("date")
    )
    by_building = (
        part.groupby(["building_id", "name", "type_cn"], as_index=False)
        .agg(
            electricity_kwh=("electricity_kwh", "sum"),
            co2_kg=("co2_kg", "sum"),
            hourly_rows=("timestamp", "size"),
            energy_coverage_rate=("energy_coverage_rate", "mean"),
        )
        .sort_values("co2_kg", ascending=False)
    )
    entries = (
        part.groupby(["date", "building_id", "name", "type_cn"], as_index=False)
        .agg(
            electricity_kwh=("electricity_kwh", "sum"),
            co2_kg=("co2_kg", "sum"),
            hourly_rows=("timestamp", "size"),
            energy_coverage_rate=("energy_coverage_rate", "mean"),
        )
        .sort_values(["date", "co2_kg"], ascending=[False, False])
    )
    total_kwh = float(part["electricity_kwh"].sum())
    total_co2_kg = float(part["co2_kg"].sum())
    period_days = int((end - start) / pd.Timedelta(days=1))

    def ledger_rows(dataframe: pd.DataFrame) -> list[dict[str, Any]]:
        rows = []
        for item in dataframe.to_dict(orient="records"):
            for key in ("electricity_kwh", "co2_kg"):
                if key in item:
                    item[key] = round(float(item[key]), 2)
            if "energy_coverage_rate" in item:
                item["energy_coverage_rate"] = round(float(item["energy_coverage_rate"]), 4)
            if "hourly_rows" in item:
                item["hourly_rows"] = int(item["hourly_rows"])
            rows.append(item)
        return rows

    return ok(
        {
            "window": {
                "start": start.strftime("%Y-%m-%d"),
                "end": (end - pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                "days": period_days,
                "hours": int(part["timestamp"].nunique()),
            },
            "summary": {
                "electricity_kwh": round(total_kwh, 2),
                "co2_kg": round(total_co2_kg, 2),
                "co2_ton": round(total_co2_kg / 1000, 3),
                "building_count": int(part["building_id"].nunique()),
                "hourly_rows": int(len(part)),
                "average_energy_coverage_rate": round(float(part["energy_coverage_rate"].mean()), 4),
            },
            "factor": {
                "factor_id": active_factor_id,
                "region": active_factor["region"],
                "year": int(active_factor["year"]),
                "factor_kg_per_kwh": float(active_factor["factor_kg_per_kwh"]),
                "source": active_factor["source"],
                "source_url": active_factor.get("source_url"),
            },
            "daily": ledger_rows(daily),
            "buildings": ledger_rows(by_building),
            "entries": ledger_rows(entries),
            "boundary": {
                "included": "范围2外购电力迁移情景",
                "excluded": ["范围1燃料与制冷剂", "范围3交通、采购与废弃物"],
                "result_status": "公开实测用电 × 湖南官方因子的迁移情景结果，不是参赛学校正式碳盘查",
            },
            "calculation": {
                "formula": (
                    "小时用电 kWh × "
                    f"{float(active_factor['factor_kg_per_kwh']):.4f} kgCO₂/kWh，随后按日和楼栋汇总"
                ),
                "activity_evidence": f"I-BLEND 小时级公开实测用电，共 {len(part)} 条活动数据",
                "factor_evidence": "生态环境部、国家统计局公告2024年第33号",
                "quality_gate": f"{len(buildings)} 栋楼活动数据通过重复、空值和负值检查",
            },
            "dataset": public_dataset_metadata(metadata),
        }
    )


@app.get("/api/alerts/statistics")
def alert_statistics(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> dict[str, Any]:
    """Aggregate rule triggers without fabricating work-order resolution status."""
    frame = merged_timeseries()
    start, end = resolve_date_window(start_date, end_date, frame)
    days = pd.date_range(start, end, freq="D", inclusive="left")
    detected_frames = []
    daily_rows = []
    for day in days:
        detected = detect_anomalies_df(frame, pd.Timestamp(day))
        high_count = int((detected["severity"] == "high").sum()) if not detected.empty else 0
        daily_rows.append(
            {
                "date": pd.Timestamp(day).strftime("%Y-%m-%d"),
                "total": int(len(detected)),
                "high": high_count,
                "medium": int(len(detected) - high_count),
            }
        )
        if not detected.empty:
            detected_frames.append(detected)

    all_alerts = (
        pd.concat(detected_frames, ignore_index=True)
        if detected_frames
        else pd.DataFrame(
            columns=[
                "anomaly_id",
                "severity",
                "anomaly_type",
                "anomaly_type_cn",
                "building_id",
                "building_name",
            ]
        )
    )
    type_rows = []
    if not all_alerts.empty:
        type_group = (
            all_alerts.groupby(["anomaly_type", "anomaly_type_cn"], as_index=False)
            .agg(
                total=("anomaly_id", "size"),
                high=("severity", lambda values: int((values == "high").sum())),
            )
            .sort_values("total", ascending=False)
        )
        type_rows = type_group.to_dict(orient="records")
    building_rows = []
    if not all_alerts.empty:
        building_group = (
            all_alerts.groupby(["building_id", "building_name"], as_index=False)
            .agg(
                total=("anomaly_id", "size"),
                high=("severity", lambda values: int((values == "high").sum())),
            )
            .sort_values("total", ascending=False)
        )
        building_rows = building_group.to_dict(orient="records")

    high_total = int((all_alerts["severity"] == "high").sum()) if not all_alerts.empty else 0
    return ok(
        {
            "window": {
                "start": start.strftime("%Y-%m-%d"),
                "end": (end - pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                "days": len(days),
            },
            "summary": {
                "total": int(len(all_alerts)),
                "high": high_total,
                "medium": int(len(all_alerts) - high_total),
                "affected_buildings": int(all_alerts["building_id"].nunique()) if not all_alerts.empty else 0,
                "rule_count": int(all_alerts["anomaly_type"].nunique()) if not all_alerts.empty else 0,
            },
            "daily": daily_rows,
            "by_type": type_rows,
            "by_building": building_rows,
            "alerts": all_alerts.to_dict(orient="records") if not all_alerts.empty else [],
            "definitions": {
                "statistic": "对所选公开数据窗口逐日运行同一套可解释规则后汇总触发次数",
                "severity": "high/medium 是规则优先级，不等同于设备故障等级",
                "resolution": "尚未接入真实工单和人工复核结果，因此不计算处置率、闭环率或真实故障率",
            },
        }
    )


class CarbonTargetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    planning_start_year: int = Field(default=2026, ge=2020, le=2059)
    target_year: int = Field(default=2030, ge=2021, le=2060)
    target_reduction_rate: float = Field(default=0.30, ge=0.05, le=0.90)
    efficiency_rate: float = Field(default=0.12, ge=0.0, le=0.50)
    clean_energy_rate: float = Field(default=0.15, ge=0.0, le=0.80)
    management_rate: float = Field(default=0.06, ge=0.0, le=0.30)
    baseline_start_date: Optional[str] = None
    baseline_end_date: Optional[str] = None


@app.post("/api/carbon/targets/run")
def run_carbon_target(request: CarbonTargetRequest) -> dict[str, Any]:
    """Run a transparent normalized target sandbox over the selected data window."""
    if request.target_year <= request.planning_start_year:
        raise HTTPException(status_code=422, detail="target_year must be later than planning_start_year")
    frame = merged_timeseries()
    start, end = resolve_date_window(
        request.baseline_start_date,
        request.baseline_end_date,
        frame,
    )
    part = frame[(frame["timestamp"] >= start) & (frame["timestamp"] < end)]
    if part.empty:
        raise HTTPException(status_code=404, detail="No data in selected target baseline window")

    baseline_kg = float(part["co2_kg"].sum())
    efficiency_reduction = baseline_kg * request.efficiency_rate
    after_efficiency = baseline_kg - efficiency_reduction
    clean_energy_reduction = after_efficiency * request.clean_energy_rate
    after_clean_energy = after_efficiency - clean_energy_reduction
    management_reduction = after_clean_energy * request.management_rate
    scenario_kg = after_clean_energy - management_reduction
    scenario_reduction = baseline_kg - scenario_kg
    scenario_reduction_rate = scenario_reduction / baseline_kg if baseline_kg else 0.0
    target_budget_kg = baseline_kg * (1 - request.target_reduction_rate)
    target_reduction_kg = baseline_kg - target_budget_kg
    gap_kg = max(scenario_kg - target_budget_kg, 0.0)

    path = []
    year_span = request.target_year - request.planning_start_year
    for year in range(request.planning_start_year, request.target_year + 1):
        progress = (year - request.planning_start_year) / year_span
        target_index = 100 * (1 - request.target_reduction_rate * progress)
        scenario_index = 100 * (1 - scenario_reduction_rate * progress)
        path.append(
            {
                "year": year,
                "target_index": round(target_index, 2),
                "scenario_index": round(scenario_index, 2),
                "target_budget_kg": round(baseline_kg * target_index / 100, 2),
                "scenario_emissions_kg": round(baseline_kg * scenario_index / 100, 2),
            }
        )

    return ok(
        {
            "baseline": {
                "window_start": start.strftime("%Y-%m-%d"),
                "window_end": (end - pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                "electricity_kwh": round(float(part["electricity_kwh"].sum()), 2),
                "co2_kg": round(baseline_kg, 2),
                "index": 100,
                "label": "公开数据窗口归一化规划基准，不是参赛学校基准年盘查值",
            },
            "target": {
                "planning_start_year": request.planning_start_year,
                "target_year": request.target_year,
                "reduction_rate": round(request.target_reduction_rate, 4),
                "budget_kg": round(target_budget_kg, 2),
                "required_reduction_kg": round(target_reduction_kg, 2),
            },
            "scenario": {
                "reduction_rate": round(scenario_reduction_rate, 4),
                "emissions_kg": round(scenario_kg, 2),
                "reduction_kg": round(scenario_reduction, 2),
                "gap_kg": round(gap_kg, 2),
                "gap_rate": round(gap_kg / baseline_kg, 4) if baseline_kg else 0.0,
                "status": "达到目标" if gap_kg <= 1e-9 else "存在缺口",
            },
            "levers": [
                {
                    "key": "efficiency",
                    "name": "设备与系统能效",
                    "input_rate": round(request.efficiency_rate, 4),
                    "reduction_kg": round(efficiency_reduction, 2),
                },
                {
                    "key": "clean_energy",
                    "name": "清洁电力替代",
                    "input_rate": round(request.clean_energy_rate, 4),
                    "reduction_kg": round(clean_energy_reduction, 2),
                },
                {
                    "key": "management",
                    "name": "运行管理优化",
                    "input_rate": round(request.management_rate, 4),
                    "reduction_kg": round(management_reduction, 2),
                },
            ],
            "path": path,
            "methodology": {
                "combination": "三个杠杆依次作用于剩余排放，避免把独立降幅直接相加造成重复计算",
                "path": "起点指数100到目标年结果采用线性插值，仅用于展示规划节奏，不是统计预测",
                "boundary": "仅覆盖外购电力迁移情景；输入比例均为用户设定的规划假设",
            },
        }
    )


class ScenarioParameters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reduction_rate: Optional[float] = Field(default=None, ge=0.0, le=0.30)


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    building_id: str = Field(min_length=1, max_length=32)
    scenario_id: str = Field(min_length=1, max_length=32)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    params: Optional[ScenarioParameters] = None


@app.post("/api/scenario/run")
def run_scenario(request: ScenarioRequest) -> dict[str, Any]:
    frame = merged_timeseries()
    building_frame, _, _, _, scenario_frame, _, metadata = load_data()
    selected_building = building_frame[building_frame["building_id"] == request.building_id]
    if selected_building.empty:
        raise HTTPException(status_code=404, detail="building_id not found")
    building = selected_building.iloc[0]

    selected_scenario = scenario_frame[scenario_frame["scenario_id"] == request.scenario_id]
    if selected_scenario.empty:
        raise HTTPException(status_code=404, detail="scenario_id not found")
    scenario = selected_scenario.iloc[0]
    if scenario["target_type"] not in {building["type"], "all"}:
        raise HTTPException(
            status_code=422,
            detail=(
                f"scenario target_type={scenario['target_type']} is incompatible with "
                f"building type={building['type']}"
            ),
        )

    default_day = default_demo_date(frame)
    start_ts = (
        parse_local_timestamp(request.start_time, "start_time")
        if request.start_time
        else default_day + pd.Timedelta(hours=18)
    )
    end_ts = (
        parse_local_timestamp(request.end_time, "end_time")
        if request.end_time
        else default_day + pd.Timedelta(hours=22)
    )
    validate_period(start_ts, end_ts, frame, max_days=7)
    part = frame[
        (frame["building_id"] == request.building_id)
        & (frame["timestamp"] >= start_ts)
        & (frame["timestamp"] < end_ts)
    ].copy()
    if part.empty:
        raise HTTPException(status_code=404, detail="No data for selected scenario period")

    reduction_rate = float(scenario["default_reduction_rate"])
    if request.params and request.params.reduction_rate is not None:
        reduction_rate = request.params.reduction_rate
    if not 0 <= reduction_rate <= 0.30:
        raise HTTPException(status_code=422, detail="reduction_rate must be between 0 and 0.30")

    before_kwh = float(part["electricity_kwh"].sum())
    before_co2 = float(part["co2_kg"].sum())
    before_peak = float(part["power_kw"].max())
    after_kwh = before_kwh * (1 - reduction_rate)
    after_co2 = before_co2 * (1 - reduction_rate)
    after_peak = before_peak * (1 - reduction_rate)
    saving_kwh = before_kwh - after_kwh
    co2_reduction = before_co2 - after_co2
    peak_reduction = before_peak - after_peak

    recommendation_level = "A" if reduction_rate >= 0.10 else "B" if reduction_rate >= 0.06 else "C"
    assumptions = [
        f"目标时段负荷按固定比例 {reduction_rate:.1%} 等比例降低。",
        "不模拟设备启停动态、反弹负荷或舒适度实测变化。",
        "碳减排由情景电力排放因子线性换算。",
    ]
    if pd.notna(scenario.get("assumption_note")):
        assumptions.append(str(scenario["assumption_note"]))
    return ok(
        {
            "building_id": request.building_id,
            "building_name": building["name"],
            "scenario_id": request.scenario_id,
            "scenario_name": scenario["name"],
            "estimate_type": "基于情景参数的原型估算",
            "period": {
                "start_time": start_ts.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end_ts.strftime("%Y-%m-%d %H:%M:%S"),
            },
            "before": {
                "electricity_kwh": round(before_kwh, 2),
                "co2_kg": round(before_co2, 2),
                "peak_power_kw": round(before_peak, 2),
            },
            "after": {
                "electricity_kwh": round(after_kwh, 2),
                "co2_kg": round(after_co2, 2),
                "peak_power_kw": round(after_peak, 2),
            },
            "improvement": {
                "saving_kwh": round(saving_kwh, 2),
                "co2_reduction_kg": round(co2_reduction, 2),
                "peak_reduction_kw": round(peak_reduction, 2),
                "peak_reduction_rate": round(reduction_rate, 4),
                "comfort_impact": scenario.get("comfort_impact", "未评估"),
                "risk_level": scenario.get("risk_level", "未评估"),
                "recommendation_level": recommendation_level,
            },
            "applicability": scenario.get("applicability", "仅适用于目标类型楼栋。"),
            "assumptions": assumptions,
            "carbon_warning": metadata.get("carbon_conversion", {}).get("warning"),
            "explanation": (
                f"{building['name']}在目标时段执行“{scenario['name']}”后，按原型参数估算可减少 "
                f"{saving_kwh:.1f} kWh 用电和 {co2_reduction:.1f} kgCO₂ 情景排放。"
            ),
        }
    )


@app.get("/api/anomalies")
def anomalies(
    date: Optional[str] = None,
    building_id: Optional[str] = None,
    severity: Optional[str] = None,
) -> dict[str, Any]:
    frame = merged_timeseries()
    demo_day = parse_date_parameter(date, frame)
    result = detect_anomalies_df(frame, demo_day)
    if building_id:
        if building_id not in set(frame["building_id"]):
            raise HTTPException(status_code=404, detail="building_id not found")
        result = result[result["building_id"] == building_id]
    if severity:
        if severity not in {"medium", "high"}:
            raise HTTPException(status_code=422, detail="severity must be medium or high")
        result = result[result["severity"] == severity]
    return ok(result.to_dict(orient="records"))


def baseline_predictions(series: pd.Series) -> pd.Series:
    """Leakage-free same-hour baseline using only previous daily lags."""
    lagged = pd.concat([series.shift(24 * day) for day in range(1, 8)], axis=1)
    previous_day = lagged.iloc[:, 0]
    historical_mean = lagged.mean(axis=1, skipna=True)
    return 0.6 * previous_day + 0.4 * historical_mean


def evaluate_baseline(building_frame: pd.DataFrame) -> dict[str, Any]:
    series = building_frame.set_index("timestamp")["electricity_kwh"].sort_index()
    predictions = baseline_predictions(series)
    valid = pd.DataFrame({"actual": series, "predicted": predictions}).dropna().tail(7 * 24)
    if valid.empty:
        raise HTTPException(status_code=400, detail="Not enough history for holdout evaluation")
    absolute_error = (valid["actual"] - valid["predicted"]).abs()
    mape_rows = valid["actual"].abs() >= 0.1
    minimum_mape_samples = max(24, int(np.ceil(len(valid) * 0.20)))
    mape = None
    if int(mape_rows.sum()) >= minimum_mape_samples:
        mape = float(
            (absolute_error[mape_rows] / valid.loc[mape_rows, "actual"].abs()).mean()
        )
    return {
        "mae_kwh": round(float(absolute_error.mean()), 4),
        "mape": round(mape, 4) if mape is not None else None,
        "sample_count": int(len(valid)),
        "mape_sample_count": int(mape_rows.sum()),
        "mape_minimum_sample_count": minimum_mape_samples,
        "evaluation_start": valid.index.min().strftime("%Y-%m-%d %H:%M:%S"),
        "evaluation_end": valid.index.max().strftime("%Y-%m-%d %H:%M:%S"),
        "method": "滚动历史留出；每个时点仅使用此前 7 天同小时数据",
    }


@app.get("/api/buildings/{building_id}/predict")
def predict(
    building_id: str,
    horizon: int = Query(default=24, ge=1, le=168),
) -> dict[str, Any]:
    frame = merged_timeseries().sort_values("timestamp")
    building_frame, _, _, _, _, _, metadata = load_data()
    if building_id not in set(building_frame["building_id"]):
        raise HTTPException(status_code=404, detail="building_id not found")
    history_frame = frame[frame["building_id"] == building_id].copy().sort_values("timestamp")
    if len(history_frame) < 8 * 24:
        raise HTTPException(status_code=400, detail="At least eight complete days are required")

    history = history_frame.set_index("timestamp")["electricity_kwh"].astype(float).copy()
    last_timestamp = history.index.max()
    factor = float(history_frame["co2_kg"].sum() / history_frame["electricity_kwh"].sum())
    future_rows = []
    for offset in range(1, horizon + 1):
        timestamp = last_timestamp + pd.Timedelta(hours=offset)
        same_hour = history[history.index.hour == timestamp.hour].tail(7)
        if same_hour.empty:
            raise HTTPException(status_code=400, detail="Missing same-hour history for forecast")
        previous_day_timestamp = timestamp - pd.Timedelta(days=1)
        previous_day_value = (
            float(history.loc[previous_day_timestamp])
            if previous_day_timestamp in history.index
            else float(same_hour.mean())
        )
        prediction = max(0.0, 0.6 * previous_day_value + 0.4 * float(same_hour.mean()))
        history.loc[timestamp] = prediction
        future_rows.append(
            {
                "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "predicted_kwh": round(prediction, 2),
                "predicted_co2_kg": round(prediction * factor, 2),
            }
        )

    peak = max(future_rows, key=lambda item: item["predicted_kwh"])
    return ok(
        {
            "building_id": building_id,
            "model_name": "可解释同小时加权基线",
            "model_id": "WeightedSameHourBaseline",
            "model_version": "v0.2",
            "metrics": evaluate_baseline(history_frame),
            "metrics_note": (
                "MAE/MAPE 来自真实 I-BLEND 历史留出回测，不是固定展示值；"
                "非零样本不足时 MAPE 显示为 N/A。"
            ),
            "forecast_origin": last_timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "prediction": future_rows,
            "peak": {
                "peak_time": peak["timestamp"],
                "peak_kwh": peak["predicted_kwh"],
            },
            "carbon_warning": metadata.get("carbon_conversion", {}).get("warning"),
        }
    )


@app.get("/api/report/weekly")
def weekly_report() -> dict[str, Any]:
    frame = merged_timeseries()
    end_day = default_demo_date(frame) + pd.Timedelta(days=1)
    start_day = end_day - pd.Timedelta(days=7)
    week_frame = frame[(frame["timestamp"] >= start_day) & (frame["timestamp"] < end_day)]
    total_kwh = float(week_frame["electricity_kwh"].sum())
    total_co2 = float(week_frame["co2_kg"].sum())
    top = (
        week_frame.groupby(["building_id", "name"], as_index=False)["co2_kg"]
        .sum()
        .sort_values("co2_kg", ascending=False)
        .head(7)
    )

    weekly_anomalies = []
    for day in pd.date_range(start_day, end_day, freq="D", inclusive="left"):
        daily = detect_anomalies_df(frame, day)
        if not daily.empty:
            weekly_anomalies.append(daily)
    anomaly_count = int(sum(len(item) for item in weekly_anomalies))

    # A fixed 4% potential is retained only as a clearly labelled sandbox
    # assumption so the report does not imply measured intervention savings.
    potential_rate = 0.04
    estimated_saving = total_kwh * potential_rate
    estimated_reduction = total_co2 * potential_rate
    _, _, _, _, _, _, metadata = load_data()
    return ok(
        {
            "week_start": start_day.strftime("%Y-%m-%d"),
            "week_end": (end_day - pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
            "total_electricity_kwh": round(total_kwh, 2),
            "total_co2_kg": round(total_co2, 2),
            "total_co2_ton": round(total_co2 / 1000, 3),
            "anomaly_count": anomaly_count,
            "anomaly_scope": "统计周期内 7 个原型数据日",
            "top_emitters": [
                {
                    "building_id": row["building_id"],
                    "name": row["name"],
                    "co2_kg": round(float(row["co2_kg"]), 2),
                }
                for _, row in top.iterrows()
            ],
            "recommended_actions": [
                {
                    "name": "课后空调与照明分区关闭（原型情景）",
                    "estimated_saving_kwh": round(estimated_saving * 0.28, 2),
                    "estimated_co2_reduction_kg": round(estimated_reduction * 0.28, 2),
                },
                {
                    "name": "餐饮楼非用餐时段待机优化（原型情景）",
                    "estimated_saving_kwh": round(estimated_saving * 0.22, 2),
                    "estimated_co2_reduction_kg": round(estimated_reduction * 0.22, 2),
                },
            ],
            "estimate_basis": "原型情景假设：周期用电降低 4%，尚未经过设备控制实验验证",
            "summary": (
                f"该原型周期总用电 {total_kwh:.1f} kWh；按湖南 2022 情景因子换算为 "
                f"{total_co2 / 1000:.2f} tCO₂，并在 7 天内识别 {anomaly_count} 条规则异常。"
            ),
            "dataset": public_dataset_metadata(metadata),
        }
    )


def detect_anomalies_df(frame: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    day_frame = frame[
        (frame["timestamp"] >= day)
        & (frame["timestamp"] < day + pd.Timedelta(days=1))
    ].copy()
    if day_frame.empty:
        return pd.DataFrame(
            columns=[
                "anomaly_id",
                "timestamp",
                "building_id",
                "building_name",
                "anomaly_type",
                "anomaly_type_cn",
                "severity",
                "current_kwh",
                "baseline_kwh",
                "occupancy_rate",
                "reason",
                "suggested_action",
            ]
        )

    history = (
        frame[frame["timestamp"] < day]
        .assign(hour=lambda item: item["timestamp"].dt.hour)
        .groupby(["building_id", "hour"], as_index=False)["electricity_kwh"]
        .agg(baseline_kwh="median", baseline_sample_count="count")
    )
    building_median = (
        frame[frame["timestamp"] < day]
        .groupby("building_id")["electricity_kwh"]
        .median()
        .to_dict()
    )
    day_frame["hour"] = day_frame["timestamp"].dt.hour
    day_frame = day_frame.merge(history, on=["building_id", "hour"], how="left")
    rows = []
    for _, row in day_frame.iterrows():
        baseline_sample_count = row.get("baseline_sample_count", 0)
        if pd.isna(baseline_sample_count) or int(baseline_sample_count) < 3:
            continue
        baseline = float(row["baseline_kwh"]) if pd.notna(row["baseline_kwh"]) else np.nan
        if not np.isfinite(baseline) or baseline <= 0.05:
            continue
        current = float(row["electricity_kwh"])
        occupancy_index = float(row["occupancy_rate"])
        hour = int(row["hour"])
        building_type = row["type"]
        change_rate = current / baseline - 1
        minimum_increase = max(0.5, float(building_median.get(row["building_id"], 0)) * 0.05)
        materially_higher = current - baseline >= minimum_increase

        anomaly_type = None
        anomaly_type_cn = None
        severity = "medium"
        reason = None
        action = None
        if occupancy_index < 0.20 and change_rate > 0.30 and materially_higher:
            anomaly_type = "low_occupancy_high_energy"
            anomaly_type_cn = "低相对占用高用电"
            severity = "high" if change_rate > 0.55 else "medium"
            reason = (
                f"相对占用指数为 {occupancy_index:.0%}，用电高于历史同小时中位数 "
                f"{change_rate:.1%}。"
            )
            action = "建议先核查照明、空调和可关闭设备；Wi-Fi 占用指标仅作辅助证据。"
        elif hour >= 22 and building_type in {"lecture", "facility", "academic"} and change_rate > 0.20 and materially_higher:
            anomaly_type = "night_standby"
            anomaly_type_cn = "夜间待机异常"
            reason = f"夜间负荷高于历史同小时中位数 {change_rate:.1%}。"
            action = "建议核查非必要待机负荷，并排除实验或服务器连续运行等合理原因。"
        elif building_type == "dining" and hour in {9, 10, 14, 15, 16, 20} and change_rate > 0.20 and materially_higher:
            anomaly_type = "dining_non_peak_high_load"
            anomaly_type_cn = "餐饮楼非高峰高负荷"
            reason = "当前处于预设非用餐高峰时段，但负荷显著高于历史同小时中位数。"
            action = "建议核查厨房、健身区和公共区域设备；该时段规则需迁移时重新标定。"
        elif change_rate > 0.55 and materially_higher:
            anomaly_type = "peak_abnormal"
            anomaly_type_cn = "峰值异常"
            severity = "high"
            reason = f"当前负荷高于历史同小时中位数 {change_rate:.1%}。"
            action = "建议核查集中启停、临时活动或设备故障，确认后再执行控制。"

        if anomaly_type:
            timestamp = pd.Timestamp(row["timestamp"])
            rows.append(
                {
                    "anomaly_id": f"A-{timestamp:%Y%m%d%H}-{row['building_id']}",
                    "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "building_id": row["building_id"],
                    "building_name": row["name"],
                    "anomaly_type": anomaly_type,
                    "anomaly_type_cn": anomaly_type_cn,
                    "severity": severity,
                    "current_kwh": round(current, 2),
                    "baseline_kwh": round(baseline, 2),
                    "occupancy_rate": round(occupancy_index, 4),
                    "reason": reason,
                    "suggested_action": action,
                }
            )
    return pd.DataFrame(rows)
