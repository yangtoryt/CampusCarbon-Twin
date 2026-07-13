# 03 API 设计

## 1. 接口设计原则

- 后端使用 FastAPI；
- 返回 JSON；
- 时间统一使用 `YYYY-MM-DD HH:mm:ss`；
- 金额、碳排、用电等字段必须带单位说明；
- 先实现读取 CSV / SQLite 的版本，后续再扩展数据库和真实设备接入。

## 2. 基础响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

错误示例：

```json
{
  "code": 400,
  "message": "building_id not found",
  "data": null
}
```

## 3. GET /api/overview

### 功能

获取校园碳总览数据。

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "date": "2026-07-01",
    "total_electricity_kwh": 18426.5,
    "total_co2_kg": 9888.0,
    "total_co2_ton": 9.89,
    "peak_power_kw": 1260.4,
    "peak_time": "20:00",
    "anomaly_count": 6,
    "recommended_scenario_count": 5,
    "estimated_saving_kwh": 820.5,
    "estimated_co2_reduction_kg": 440.2
  }
}
```

### 前端用途

首页顶部指标卡片。

---

## 4. GET /api/buildings

### 功能

获取楼栋列表与当天状态。

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "building_id": "B001",
      "name": "Lecture Building",
      "type": "lecture",
      "type_cn": "教学楼",
      "area_m2": 12000,
      "today_electricity_kwh": 3200.5,
      "today_co2_kg": 1717.5,
      "current_occupancy_rate": 0.32,
      "status": "warning",
      "anomaly_count": 2
    }
  ]
}
```

### 前端用途

楼栋列表页、楼栋排行、首页地图卡片。

---

## 5. GET /api/buildings/{building_id}

### 功能

获取单栋楼基础信息和当天汇总。

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "building_id": "B001",
    "name": "Lecture Building",
    "type_cn": "教学楼",
    "area_m2": 12000,
    "floors": 5,
    "open_time": "08:00",
    "close_time": "22:00",
    "capacity": 1200,
    "today_electricity_kwh": 3200.5,
    "today_co2_kg": 1717.5,
    "peak_power_kw": 210.3,
    "peak_time": "15:00",
    "avg_occupancy_rate": 0.48,
    "status": "warning"
  }
}
```

### 前端用途

楼栋详情页顶部信息区。

---

## 6. GET /api/buildings/{building_id}/timeseries

### 功能

获取楼栋时间序列数据。

### Query 参数

| 参数 | 必填 | 示例 | 说明 |
|---|---|---|---|
| start | 否 | 2026-07-01 00:00:00 | 起始时间 |
| end | 否 | 2026-07-01 23:00:00 | 结束时间 |

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "building_id": "B001",
    "series": [
      {
        "timestamp": "2026-07-01 10:00:00",
        "electricity_kwh": 86.5,
        "co2_kg": 46.4,
        "occupancy_rate": 0.53,
        "occupancy_count": 640
      }
    ]
  }
}
```

### 前端用途

楼栋详情页的用电曲线、占用率曲线、碳排曲线。

---

## 7. GET /api/buildings/{building_id}/predict

### 功能

获取未来 24 小时预测结果。

### Query 参数

| 参数 | 必填 | 示例 | 说明 |
|---|---|---|---|
| horizon | 否 | 24 | 预测小时数，默认 24 |

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "building_id": "B001",
    "model_name": "RandomForest",
    "model_version": "v0.1",
    "metrics": {
      "mae": 8.6,
      "mape": 0.092
    },
    "prediction": [
      {
        "timestamp": "2026-07-02 10:00:00",
        "predicted_kwh": 88.2,
        "predicted_co2_kg": 47.3
      }
    ],
    "peak": {
      "peak_time": "2026-07-02 15:00:00",
      "peak_kwh": 120.4
    }
  }
}
```

### 前端用途

预测页面、楼栋详情页预测卡片。

---

## 8. GET /api/anomalies

### 功能

获取异常识别列表。

### Query 参数

| 参数 | 必填 | 示例 | 说明 |
|---|---|---|---|
| date | 否 | 2026-07-01 | 日期 |
| building_id | 否 | B001 | 楼栋 |
| severity | 否 | high | 严重等级 |

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "anomaly_id": "A001",
      "timestamp": "2026-07-01 22:00:00",
      "building_id": "B001",
      "building_name": "Lecture Building",
      "anomaly_type": "low_occupancy_high_energy",
      "anomaly_type_cn": "低占用高用电",
      "severity": "high",
      "current_kwh": 72.5,
      "baseline_kwh": 45.0,
      "occupancy_rate": 0.08,
      "reason": "占用率低于 10%，但用电量高于历史同类时段均值 61.1%。",
      "suggested_action": "建议提前关闭部分空调与照明。"
    }
  ]
}
```

### 前端用途

异常识别页、首页异常提醒卡片。

---

## 9. POST /api/scenario/run

### 功能

运行低碳策略模拟。

### 请求示例

```json
{
  "building_id": "B001",
  "scenario_id": "S001",
  "start_time": "2026-07-01 18:00:00",
  "end_time": "2026-07-01 22:00:00",
  "params": {
    "reduction_rate": 0.08,
    "comfort_weight": 0.2
  }
}
```

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "building_id": "B001",
    "scenario_id": "S001",
    "scenario_name": "教学楼空调提前关闭 30 分钟",
    "before": {
      "electricity_kwh": 520.0,
      "co2_kg": 279.0,
      "peak_power_kw": 145.0
    },
    "after": {
      "electricity_kwh": 478.4,
      "co2_kg": 256.7,
      "peak_power_kw": 132.0
    },
    "improvement": {
      "saving_kwh": 41.6,
      "co2_reduction_kg": 22.3,
      "peak_reduction_kw": 13.0,
      "peak_reduction_rate": 0.0897,
      "comfort_impact": "低",
      "risk_level": "中",
      "recommendation_level": "A"
    },
    "explanation": "该教学楼在 20:00 后占用率下降，但历史负荷维持高位，适合执行空调提前关闭和照明分区策略。"
  }
}
```

### 前端用途

策略沙盘页的核心交互。

---

## 10. GET /api/scenarios

### 功能

获取可选策略列表。

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "scenario_id": "S001",
      "name": "教学楼空调提前关闭 30 分钟",
      "target_type": "lecture",
      "description": "低占用时段提前关闭部分空调与照明。",
      "default_reduction_rate": 0.08,
      "comfort_impact": "低"
    },
    {
      "scenario_id": "S003",
      "name": "食堂非饭点待机优化",
      "target_type": "dining",
      "description": "降低非饭点厨房和照明设备待机负荷。",
      "default_reduction_rate": 0.10,
      "comfort_impact": "低"
    }
  ]
}
```

---

## 11. GET /api/report/weekly

### 功能

生成本周低碳调度报告数据。

### 返回示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "week": "2026-W27",
    "total_electricity_kwh": 128900.2,
    "total_co2_kg": 69176.0,
    "anomaly_count": 32,
    "top_emitters": [
      {
        "building_id": "B004",
        "name": "Dormitory A",
        "co2_kg": 18800.5
      }
    ],
    "recommended_actions": [
      {
        "name": "教学楼空调提前关闭 30 分钟",
        "estimated_saving_kwh": 420.0,
        "estimated_co2_reduction_kg": 225.4
      }
    ],
    "summary": "本周校园总用电 128900.2 kWh，碳排放 69.18 tCO2，识别异常 32 条，预计通过策略优化可减排 1.26 tCO2。"
  }
}
```

---

## 12. Day 2 最小接口实现顺序

优先级如下：

1. `/api/overview`
2. `/api/buildings`
3. `/api/buildings/{building_id}/timeseries`
4. `/api/anomalies`
5. `/api/scenarios`
6. `/api/scenario/run`
7. `/api/buildings/{building_id}/predict`
8. `/api/report/weekly`

先让首页跑起来，再扩展其他页面。
