from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

np.random.seed(42)

buildings = pd.DataFrame([
    {
        "building_id": "B001",
        "name": "Lecture Building",
        "type": "lecture",
        "type_cn": "教学楼",
        "area_m2": 12000,
        "floors": 5,
        "open_time": "08:00",
        "close_time": "22:00",
        "capacity": 1200,
        "has_hvac": True,
        "has_ev_charger": False,
        "description": "主要教学楼，白天课程密集，晚间可能存在空转风险。"
    },
    {
        "building_id": "B002",
        "name": "Library",
        "type": "library",
        "type_cn": "图书馆",
        "area_m2": 18000,
        "floors": 6,
        "open_time": "08:00",
        "close_time": "23:00",
        "capacity": 2000,
        "has_hvac": True,
        "has_ev_charger": False,
        "description": "图书馆与自习空间，晚间占用率相对较高。"
    },
    {
        "building_id": "B003",
        "name": "Dining Hall",
        "type": "dining",
        "type_cn": "食堂",
        "area_m2": 8000,
        "floors": 3,
        "open_time": "06:00",
        "close_time": "21:00",
        "capacity": 1500,
        "has_hvac": True,
        "has_ev_charger": False,
        "description": "餐饮建筑，饭点负荷峰值明显。"
    },
    {
        "building_id": "B004",
        "name": "Dormitory A",
        "type": "dormitory",
        "type_cn": "宿舍",
        "area_m2": 20000,
        "floors": 12,
        "open_time": "00:00",
        "close_time": "23:59",
        "capacity": 3000,
        "has_hvac": False,
        "has_ev_charger": False,
        "description": "学生宿舍，夜间生活用电峰值明显。"
    },
    {
        "building_id": "B005",
        "name": "Facility Building",
        "type": "facility",
        "type_cn": "设施楼",
        "area_m2": 6000,
        "floors": 4,
        "open_time": "08:00",
        "close_time": "18:00",
        "capacity": 500,
        "has_hvac": True,
        "has_ev_charger": True,
        "description": "实验设备与充电桩示范建筑。"
    },
])

buildings.to_csv(DATA_DIR / "building.csv", index=False, encoding="utf-8-sig")

emission_factor = pd.DataFrame([
    {
        "factor_id": "EF_CN_2022",
        "region": "全国",
        "year": 2022,
        "factor_kg_per_kwh": 0.5366,
        "source": "生态环境部、国家统计局",
        "note": "全国电力平均二氧化碳排放因子，平台演示默认值。"
    },
    {
        "factor_id": "EF_HUNAN_2022",
        "region": "湖南",
        "year": 2022,
        "factor_kg_per_kwh": 0.4900,
        "source": "生态环境部、国家统计局",
        "note": "湖南省电力平均二氧化碳排放因子，可用于湖南高校迁移演示。"
    },
])
emission_factor.to_csv(DATA_DIR / "emission_factor.csv", index=False, encoding="utf-8-sig")

scenarios = pd.DataFrame([
    {
        "scenario_id": "S001",
        "name": "教学楼空调提前关闭 30 分钟",
        "target_type": "lecture",
        "default_reduction_rate": 0.08,
        "comfort_impact": "低",
        "risk_level": "中",
        "description": "低占用时段提前关闭部分空调与照明，适用于晚间课程结束后的教学楼。"
    },
    {
        "scenario_id": "S002",
        "name": "图书馆分区照明",
        "target_type": "library",
        "default_reduction_rate": 0.06,
        "comfort_impact": "低",
        "risk_level": "低",
        "description": "在低占用区域降低照明强度，保持主要自习区域舒适度。"
    },
    {
        "scenario_id": "S003",
        "name": "食堂非饭点待机优化",
        "target_type": "dining",
        "default_reduction_rate": 0.10,
        "comfort_impact": "低",
        "risk_level": "中",
        "description": "降低非饭点厨房设备和照明设备待机负荷。"
    },
    {
        "scenario_id": "S004",
        "name": "宿舍洗衣 / 热水错峰",
        "target_type": "dormitory",
        "default_reduction_rate": 0.05,
        "comfort_impact": "中",
        "risk_level": "中",
        "description": "将部分非刚性生活负荷后移，降低晚高峰负荷。"
    },
    {
        "scenario_id": "S005",
        "name": "充电桩夜间错峰",
        "target_type": "facility",
        "default_reduction_rate": 0.12,
        "comfort_impact": "低",
        "risk_level": "低",
        "description": "将 18:00-21:00 部分充电负荷转移到 23:00 后。"
    },
])
scenarios.to_csv(DATA_DIR / "scenario.csv", index=False, encoding="utf-8-sig")


def occupancy_profile(building_type: str, hour: int, day_of_week: int) -> float:
    is_weekend = day_of_week >= 5

    if building_type == "lecture":
        if is_weekend:
            base = 0.10 if 8 <= hour <= 22 else 0.02
        else:
            if 8 <= hour <= 12 or 14 <= hour <= 17:
                base = 0.65
            elif 18 <= hour <= 21:
                base = 0.28
            else:
                base = 0.04
    elif building_type == "library":
        if 8 <= hour <= 11:
            base = 0.35
        elif 12 <= hour <= 17:
            base = 0.55
        elif 18 <= hour <= 22:
            base = 0.72
        else:
            base = 0.08
    elif building_type == "dining":
        if 6 <= hour <= 8 or 11 <= hour <= 13 or 17 <= hour <= 19:
            base = 0.80
        elif 9 <= hour <= 10 or 14 <= hour <= 16:
            base = 0.18
        else:
            base = 0.05
    elif building_type == "dormitory":
        if 0 <= hour <= 6:
            base = 0.88
        elif 7 <= hour <= 8:
            base = 0.55
        elif 9 <= hour <= 17:
            base = 0.30 if not is_weekend else 0.58
        elif 18 <= hour <= 23:
            base = 0.78
        else:
            base = 0.50
    elif building_type == "facility":
        if 8 <= hour <= 18 and not is_weekend:
            base = 0.45
        elif 18 < hour <= 21:
            base = 0.18
        else:
            base = 0.05
    else:
        base = 0.3

    noise = np.random.normal(0, 0.04)
    return float(np.clip(base + noise, 0, 1))


def energy_profile(row, hour: int, occ_rate: float, day_of_week: int) -> float:
    btype = row["type"]
    area_factor = row["area_m2"] / 10000
    is_weekend = day_of_week >= 5

    base_map = {
        "lecture": 35,
        "library": 50,
        "dining": 45,
        "dormitory": 70,
        "facility": 32,
    }
    base = base_map.get(btype, 35) * area_factor

    # 人流相关负荷
    occupancy_load = occ_rate * {
        "lecture": 80,
        "library": 65,
        "dining": 90,
        "dormitory": 55,
        "facility": 45,
    }.get(btype, 50) * area_factor

    # 时段负荷
    evening_boost = 0
    if btype == "dormitory" and 18 <= hour <= 23:
        evening_boost = 55 * area_factor
    if btype == "library" and 18 <= hour <= 22:
        evening_boost = 30 * area_factor
    if btype == "dining" and (6 <= hour <= 8 or 11 <= hour <= 13 or 17 <= hour <= 19):
        evening_boost = 65 * area_factor
    if btype == "facility" and 18 <= hour <= 21:
        # 虚拟充电桩晚高峰
        evening_boost = 40 * area_factor

    weekend_factor = 0.85 if is_weekend and btype in ["lecture", "facility"] else 1.0

    # 制造一些可识别异常：教学楼晚间空转，食堂非饭点待机偏高
    anomaly_boost = 0
    if btype == "lecture" and hour in [21, 22] and occ_rate < 0.2:
        anomaly_boost = 42 * area_factor
    if btype == "dining" and hour in [15, 16] and occ_rate < 0.25:
        anomaly_boost = 35 * area_factor
    if btype == "facility" and hour in [20, 21]:
        anomaly_boost = 30 * area_factor

    noise = np.random.normal(0, 6)
    kwh = (base + occupancy_load + evening_boost + anomaly_boost + noise) * weekend_factor
    return float(max(kwh, 5))


# 生成最近 21 天小时级数据，固定日期便于展示
timestamps = pd.date_range("2026-07-01 00:00:00", periods=21 * 24, freq="h")

energy_rows = []
occupancy_rows = []

for ts in timestamps:
    hour = ts.hour
    dow = ts.dayofweek
    for _, b in buildings.iterrows():
        occ_rate = occupancy_profile(b["type"], hour, dow)
        occ_count = int(round(occ_rate * int(b["capacity"])))
        kwh = energy_profile(b, hour, occ_rate, dow)
        energy_rows.append({
            "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "building_id": b["building_id"],
            "electricity_kwh": round(kwh, 2),
            "power_kw": round(kwh, 2),
            "data_source": "mock"
        })
        occupancy_rows.append({
            "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "building_id": b["building_id"],
            "occupancy_count": occ_count,
            "occupancy_rate": round(occ_rate, 4),
            "data_source": "mock"
        })

pd.DataFrame(energy_rows).to_csv(DATA_DIR / "energy_hourly.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(occupancy_rows).to_csv(DATA_DIR / "occupancy_hourly.csv", index=False, encoding="utf-8-sig")

print("Mock data generated in:", DATA_DIR)
print("- building.csv")
print("- energy_hourly.csv")
print("- occupancy_hourly.csv")
print("- emission_factor.csv")
print("- scenario.csv")
