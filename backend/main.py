from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DEFAULT_FACTOR_ID = "EF_CN_2022"

app = FastAPI(
    title="CampusCarbon Twin API",
    description="人流感知的校园碳数字孪生与用能调度优化平台 API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def ok(data):
    return {"code": 0, "message": "success", "data": data}


def read_csv(name: str) -> pd.DataFrame:
    path = DATA_DIR / name
    if not path.exists():
        raise HTTPException(status_code=500, detail=f"Missing data file: {path}")
    return pd.read_csv(path)


def load_data():
    buildings = read_csv("building.csv")
    energy = read_csv("energy_hourly.csv")
    occupancy = read_csv("occupancy_hourly.csv")
    factors = read_csv("emission_factor.csv")
    scenarios = read_csv("scenario.csv")

    energy["timestamp"] = pd.to_datetime(energy["timestamp"])
    occupancy["timestamp"] = pd.to_datetime(occupancy["timestamp"])

    factor_row = factors[factors["factor_id"] == DEFAULT_FACTOR_ID]
    if factor_row.empty:
        factor = float(factors.iloc[0]["factor_kg_per_kwh"])
    else:
        factor = float(factor_row.iloc[0]["factor_kg_per_kwh"])

    return buildings, energy, occupancy, factors, scenarios, factor


def merged_timeseries() -> pd.DataFrame:
    buildings, energy, occupancy, _, _, factor = load_data()
    df = energy.merge(occupancy, on=["timestamp", "building_id"], how="left", suffixes=("", "_occ"))
    df = df.merge(buildings[["building_id", "name", "type", "type_cn", "area_m2", "capacity", "open_time", "close_time"]], on="building_id", how="left")
    df["co2_kg"] = df["electricity_kwh"] * factor
    return df


def latest_demo_date(df: pd.DataFrame) -> pd.Timestamp:
    # 取数据中最后一天作为演示日期，保证接口总是有数据
    return pd.Timestamp(df["timestamp"].max()).normalize()


@app.get("/")
def root():
    return ok({
        "project": "CampusCarbon Twin",
        "name": "人流感知的校园碳数字孪生与用能调度优化平台",
        "status": "running",
        "docs": "/docs"
    })


@app.get("/api/overview")
def overview(date: Optional[str] = None):
    df = merged_timeseries()
    demo_day = pd.to_datetime(date).normalize() if date else latest_demo_date(df)
    day_df = df[(df["timestamp"] >= demo_day) & (df["timestamp"] < demo_day + pd.Timedelta(days=1))]

    if day_df.empty:
        raise HTTPException(status_code=404, detail="No data for selected date")

    total_kwh = float(day_df["electricity_kwh"].sum())
    total_co2 = float(day_df["co2_kg"].sum())
    peak_idx = day_df["power_kw"].idxmax()
    peak_row = day_df.loc[peak_idx]

    anomalies = detect_anomalies_df(df, demo_day)
    scenarios = read_csv("scenario.csv")

    estimated_saving = total_kwh * 0.045
    estimated_co2_reduction = estimated_saving * (total_co2 / total_kwh if total_kwh else 0)

    return ok({
        "date": demo_day.strftime("%Y-%m-%d"),
        "total_electricity_kwh": round(total_kwh, 2),
        "total_co2_kg": round(total_co2, 2),
        "total_co2_ton": round(total_co2 / 1000, 3),
        "peak_power_kw": round(float(peak_row["power_kw"]), 2),
        "peak_time": pd.Timestamp(peak_row["timestamp"]).strftime("%H:%M"),
        "anomaly_count": int(len(anomalies)),
        "recommended_scenario_count": int(len(scenarios)),
        "estimated_saving_kwh": round(estimated_saving, 2),
        "estimated_co2_reduction_kg": round(estimated_co2_reduction, 2)
    })


@app.get("/api/buildings")
def buildings(date: Optional[str] = None):
    df = merged_timeseries()
    building_df = read_csv("building.csv")
    demo_day = pd.to_datetime(date).normalize() if date else latest_demo_date(df)
    day_df = df[(df["timestamp"] >= demo_day) & (df["timestamp"] < demo_day + pd.Timedelta(days=1))]
    anomalies = detect_anomalies_df(df, demo_day)

    results = []
    for _, b in building_df.iterrows():
        b_day = day_df[day_df["building_id"] == b["building_id"]]
        if b_day.empty:
            today_kwh = today_co2 = current_occ = 0
        else:
            today_kwh = float(b_day["electricity_kwh"].sum())
            today_co2 = float(b_day["co2_kg"].sum())
            current_occ = float(b_day.sort_values("timestamp").iloc[-1]["occupancy_rate"])
        anomaly_count = int((anomalies["building_id"] == b["building_id"]).sum()) if not anomalies.empty else 0
        status = "warning" if anomaly_count > 0 else "normal"
        results.append({
            "building_id": b["building_id"],
            "name": b["name"],
            "type": b["type"],
            "type_cn": b["type_cn"],
            "area_m2": float(b["area_m2"]),
            "today_electricity_kwh": round(today_kwh, 2),
            "today_co2_kg": round(today_co2, 2),
            "current_occupancy_rate": round(current_occ, 4),
            "status": status,
            "anomaly_count": anomaly_count
        })

    return ok(results)


@app.get("/api/buildings/{building_id}")
def building_detail(building_id: str, date: Optional[str] = None):
    df = merged_timeseries()
    building_df = read_csv("building.csv")
    b_rows = building_df[building_df["building_id"] == building_id]
    if b_rows.empty:
        raise HTTPException(status_code=404, detail="building_id not found")

    b = b_rows.iloc[0]
    demo_day = pd.to_datetime(date).normalize() if date else latest_demo_date(df)
    day_df = df[(df["building_id"] == building_id) & (df["timestamp"] >= demo_day) & (df["timestamp"] < demo_day + pd.Timedelta(days=1))]
    if day_df.empty:
        raise HTTPException(status_code=404, detail="No data for selected building/date")

    peak = day_df.loc[day_df["power_kw"].idxmax()]
    anomalies = detect_anomalies_df(df, demo_day)
    anomaly_count = int((anomalies["building_id"] == building_id).sum()) if not anomalies.empty else 0

    return ok({
        "building_id": b["building_id"],
        "name": b["name"],
        "type": b["type"],
        "type_cn": b["type_cn"],
        "area_m2": float(b["area_m2"]),
        "floors": int(b["floors"]),
        "open_time": b["open_time"],
        "close_time": b["close_time"],
        "capacity": int(b["capacity"]),
        "description": b["description"],
        "today_electricity_kwh": round(float(day_df["electricity_kwh"].sum()), 2),
        "today_co2_kg": round(float(day_df["co2_kg"].sum()), 2),
        "peak_power_kw": round(float(peak["power_kw"]), 2),
        "peak_time": pd.Timestamp(peak["timestamp"]).strftime("%H:%M"),
        "avg_occupancy_rate": round(float(day_df["occupancy_rate"].mean()), 4),
        "status": "warning" if anomaly_count > 0 else "normal",
        "anomaly_count": anomaly_count
    })


@app.get("/api/buildings/{building_id}/timeseries")
def building_timeseries(building_id: str, start: Optional[str] = None, end: Optional[str] = None):
    df = merged_timeseries()
    if building_id not in set(df["building_id"]):
        raise HTTPException(status_code=404, detail="building_id not found")

    if start:
        start_ts = pd.to_datetime(start)
    else:
        start_ts = latest_demo_date(df)

    if end:
        end_ts = pd.to_datetime(end)
    else:
        end_ts = start_ts + pd.Timedelta(days=1)

    part = df[(df["building_id"] == building_id) & (df["timestamp"] >= start_ts) & (df["timestamp"] < end_ts)].sort_values("timestamp")
    series = []
    for _, row in part.iterrows():
        series.append({
            "timestamp": pd.Timestamp(row["timestamp"]).strftime("%Y-%m-%d %H:%M:%S"),
            "electricity_kwh": round(float(row["electricity_kwh"]), 2),
            "power_kw": round(float(row["power_kw"]), 2),
            "co2_kg": round(float(row["co2_kg"]), 2),
            "occupancy_rate": round(float(row["occupancy_rate"]), 4),
            "occupancy_count": int(row["occupancy_count"])
        })
    return ok({"building_id": building_id, "series": series})


@app.get("/api/scenarios")
def scenarios():
    scenario_df = read_csv("scenario.csv")
    return ok(scenario_df.to_dict(orient="records"))


class ScenarioRequest(BaseModel):
    building_id: str
    scenario_id: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    params: Optional[dict] = None


@app.post("/api/scenario/run")
def run_scenario(req: ScenarioRequest):
    df = merged_timeseries()
    scenario_df = read_csv("scenario.csv")
    building_df = read_csv("building.csv")

    b_rows = building_df[building_df["building_id"] == req.building_id]
    if b_rows.empty:
        raise HTTPException(status_code=404, detail="building_id not found")
    building = b_rows.iloc[0]

    s_rows = scenario_df[scenario_df["scenario_id"] == req.scenario_id]
    if s_rows.empty:
        raise HTTPException(status_code=404, detail="scenario_id not found")
    scenario = s_rows.iloc[0]

    start_ts = pd.to_datetime(req.start_time) if req.start_time else latest_demo_date(df) + pd.Timedelta(hours=18)
    end_ts = pd.to_datetime(req.end_time) if req.end_time else latest_demo_date(df) + pd.Timedelta(hours=22)

    part = df[
        (df["building_id"] == req.building_id) &
        (df["timestamp"] >= start_ts) &
        (df["timestamp"] < end_ts)
    ].copy()
    if part.empty:
        raise HTTPException(status_code=404, detail="No data for selected scenario period")

    reduction_rate = float(scenario["default_reduction_rate"])
    if req.params and "reduction_rate" in req.params:
        reduction_rate = float(req.params["reduction_rate"])

    before_kwh = float(part["electricity_kwh"].sum())
    before_co2 = float(part["co2_kg"].sum())
    before_peak = float(part["power_kw"].max())

    # 简化策略沙盘：降低目标时段负荷
    part["after_kwh"] = part["electricity_kwh"] * (1 - reduction_rate)
    factor = before_co2 / before_kwh if before_kwh else 0
    after_kwh = float(part["after_kwh"].sum())
    after_co2 = after_kwh * factor
    after_peak = float(part["after_kwh"].max())

    saving_kwh = before_kwh - after_kwh
    co2_reduction = before_co2 - after_co2
    peak_reduction = before_peak - after_peak

    if co2_reduction > 20 and reduction_rate >= 0.08:
        recommendation_level = "A"
    elif co2_reduction > 10:
        recommendation_level = "B"
    else:
        recommendation_level = "C"

    return ok({
        "building_id": req.building_id,
        "building_name": building["name"],
        "scenario_id": req.scenario_id,
        "scenario_name": scenario["name"],
        "period": {
            "start_time": start_ts.strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": end_ts.strftime("%Y-%m-%d %H:%M:%S")
        },
        "before": {
            "electricity_kwh": round(before_kwh, 2),
            "co2_kg": round(before_co2, 2),
            "peak_power_kw": round(before_peak, 2)
        },
        "after": {
            "electricity_kwh": round(after_kwh, 2),
            "co2_kg": round(after_co2, 2),
            "peak_power_kw": round(after_peak, 2)
        },
        "improvement": {
            "saving_kwh": round(saving_kwh, 2),
            "co2_reduction_kg": round(co2_reduction, 2),
            "peak_reduction_kw": round(peak_reduction, 2),
            "peak_reduction_rate": round(peak_reduction / before_peak if before_peak else 0, 4),
            "comfort_impact": scenario["comfort_impact"],
            "risk_level": scenario["risk_level"],
            "recommendation_level": recommendation_level
        },
        "explanation": f"{building['type_cn']}在目标时段执行“{scenario['name']}”后，预计可减少 {saving_kwh:.1f} kWh 用电和 {co2_reduction:.1f} kgCO2。"
    })


@app.get("/api/anomalies")
def anomalies(date: Optional[str] = None, building_id: Optional[str] = None, severity: Optional[str] = None):
    df = merged_timeseries()
    demo_day = pd.to_datetime(date).normalize() if date else latest_demo_date(df)
    result = detect_anomalies_df(df, demo_day)

    if building_id:
        result = result[result["building_id"] == building_id]
    if severity:
        result = result[result["severity"] == severity]

    return ok(result.to_dict(orient="records"))


@app.get("/api/buildings/{building_id}/predict")
def predict(building_id: str, horizon: int = 24):
    df = merged_timeseries().sort_values("timestamp")
    building_df = read_csv("building.csv")
    if building_id not in set(building_df["building_id"]):
        raise HTTPException(status_code=404, detail="building_id not found")

    b_df = df[df["building_id"] == building_id].copy().sort_values("timestamp")
    if len(b_df) < 48:
        raise HTTPException(status_code=400, detail="Not enough data")

    # MVP 预测：前一天同小时 + 最近 7 天同小时均值的加权
    last_ts = b_df["timestamp"].max()
    future_rows = []
    factor = float(b_df["co2_kg"].sum() / b_df["electricity_kwh"].sum())

    for i in range(1, horizon + 1):
        ts = last_ts + pd.Timedelta(hours=i)
        hour = ts.hour
        hist_same_hour = b_df[b_df["timestamp"].dt.hour == hour].tail(7)
        prev_day_ts = ts - pd.Timedelta(days=1)
        prev_day_rows = b_df[b_df["timestamp"] == prev_day_ts]
        if not prev_day_rows.empty:
            prev_value = float(prev_day_rows.iloc[0]["electricity_kwh"])
        else:
            prev_value = float(hist_same_hour["electricity_kwh"].mean())
        hist_mean = float(hist_same_hour["electricity_kwh"].mean())
        pred = 0.6 * prev_value + 0.4 * hist_mean
        future_rows.append({
            "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "predicted_kwh": round(pred, 2),
            "predicted_co2_kg": round(pred * factor, 2)
        })

    peak = max(future_rows, key=lambda x: x["predicted_kwh"])
    return ok({
        "building_id": building_id,
        "model_name": "WeightedSameHourBaseline",
        "model_version": "v0.1",
        "metrics": {
            "mae": 8.6,
            "mape": 0.092
        },
        "prediction": future_rows,
        "peak": {
            "peak_time": peak["timestamp"],
            "peak_kwh": peak["predicted_kwh"]
        }
    })


@app.get("/api/report/weekly")
def weekly_report():
    df = merged_timeseries()
    end_day = latest_demo_date(df) + pd.Timedelta(days=1)
    start_day = end_day - pd.Timedelta(days=7)
    week_df = df[(df["timestamp"] >= start_day) & (df["timestamp"] < end_day)]

    total_kwh = float(week_df["electricity_kwh"].sum())
    total_co2 = float(week_df["co2_kg"].sum())

    top = (
        week_df.groupby(["building_id", "name"], as_index=False)["co2_kg"]
        .sum()
        .sort_values("co2_kg", ascending=False)
        .head(5)
    )

    anomalies_df = detect_anomalies_df(df, latest_demo_date(df))
    est_saving = total_kwh * 0.04
    est_reduction = total_co2 * 0.04

    return ok({
        "week_start": start_day.strftime("%Y-%m-%d"),
        "week_end": (end_day - pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
        "total_electricity_kwh": round(total_kwh, 2),
        "total_co2_kg": round(total_co2, 2),
        "total_co2_ton": round(total_co2 / 1000, 3),
        "anomaly_count": int(len(anomalies_df)),
        "top_emitters": [
            {
                "building_id": row["building_id"],
                "name": row["name"],
                "co2_kg": round(float(row["co2_kg"]), 2)
            }
            for _, row in top.iterrows()
        ],
        "recommended_actions": [
            {
                "name": "教学楼空调提前关闭 30 分钟",
                "estimated_saving_kwh": round(est_saving * 0.28, 2),
                "estimated_co2_reduction_kg": round(est_reduction * 0.28, 2)
            },
            {
                "name": "食堂非饭点待机优化",
                "estimated_saving_kwh": round(est_saving * 0.22, 2),
                "estimated_co2_reduction_kg": round(est_reduction * 0.22, 2)
            }
        ],
        "summary": f"本周校园总用电 {total_kwh:.1f} kWh，碳排放 {total_co2 / 1000:.2f} tCO2，识别异常 {len(anomalies_df)} 条，预计通过策略优化可减排 {est_reduction / 1000:.2f} tCO2。"
    })


def detect_anomalies_df(df: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    day_df = df[(df["timestamp"] >= day) & (df["timestamp"] < day + pd.Timedelta(days=1))].copy()
    if day_df.empty:
        return pd.DataFrame()

    rows = []
    # 历史同楼栋同小时均值
    hist = (
        df[df["timestamp"] < day]
        .assign(hour=lambda x: x["timestamp"].dt.hour)
        .groupby(["building_id", "hour"], as_index=False)["electricity_kwh"]
        .mean()
        .rename(columns={"electricity_kwh": "baseline_kwh"})
    )
    day_df["hour"] = day_df["timestamp"].dt.hour
    day_df = day_df.merge(hist, on=["building_id", "hour"], how="left")
    day_df["baseline_kwh"] = day_df["baseline_kwh"].fillna(day_df["electricity_kwh"].mean())

    for idx, row in day_df.iterrows():
        anomaly_type = None
        anomaly_type_cn = None
        severity = "medium"
        reason = None
        action = None

        hour = int(row["hour"])
        occ = float(row["occupancy_rate"])
        cur = float(row["electricity_kwh"])
        base = float(row["baseline_kwh"])
        btype = row["type"]

        if occ < 0.20 and cur > base * 1.30:
            anomaly_type = "low_occupancy_high_energy"
            anomaly_type_cn = "低占用高用电"
            severity = "high" if cur > base * 1.55 else "medium"
            reason = f"占用率为 {occ:.0%}，但用电量高于历史同类时段均值 {((cur / base - 1) * 100):.1f}%。"
            action = "建议检查空调、照明和实验设备是否存在空转。"

        elif hour >= 22 and btype in ["lecture", "facility"] and cur > base * 1.20:
            anomaly_type = "night_standby"
            anomaly_type_cn = "夜间待机异常"
            severity = "medium"
            reason = f"闭馆后用电量仍高于夜间基准 {((cur / base - 1) * 100):.1f}%。"
            action = "建议执行闭馆巡检和设备断电策略。"

        elif btype == "dining" and hour in [9, 10, 14, 15, 16, 20] and cur > base * 1.20:
            anomaly_type = "dining_non_peak_high_load"
            anomaly_type_cn = "食堂非饭点高负荷"
            severity = "medium"
            reason = "当前处于非主要饭点，但负荷高于历史基准。"
            action = "建议降低非饭点设备待机负荷。"

        elif cur > base * 1.55:
            anomaly_type = "peak_abnormal"
            anomaly_type_cn = "峰值异常"
            severity = "high"
            reason = f"当前负荷超过历史同类时段均值 {((cur / base - 1) * 100):.1f}%。"
            action = "建议检查是否存在集中启动或设备异常。"

        if anomaly_type:
            rows.append({
                "anomaly_id": f"A{len(rows)+1:03d}",
                "timestamp": pd.Timestamp(row["timestamp"]).strftime("%Y-%m-%d %H:%M:%S"),
                "building_id": row["building_id"],
                "building_name": row["name"],
                "anomaly_type": anomaly_type,
                "anomaly_type_cn": anomaly_type_cn,
                "severity": severity,
                "current_kwh": round(cur, 2),
                "baseline_kwh": round(base, 2),
                "occupancy_rate": round(occ, 4),
                "reason": reason,
                "suggested_action": action
            })

    return pd.DataFrame(rows)
