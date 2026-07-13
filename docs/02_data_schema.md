# 02 数据表设计

## 1. 数据设计原则

本项目优先保证 10 天内可落地，因此采用轻量数据结构：

- 开发阶段使用 CSV / SQLite；
- 字段设计保留后续接入真实数据的扩展空间；
- 先用 mock 数据跑通功能，再替换 I-BLEND 公开数据；
- 所有碳排计算必须保留单位和碳因子来源字段。

## 2. building.csv：楼栋基础信息表

### 用途

描述校园中的楼栋对象。

### 字段

| 字段 | 类型 | 示例 | 说明 |
|---|---|---|---|
| building_id | string | B001 | 楼栋唯一编号 |
| name | string | Lecture Building | 楼栋名称 |
| type | string | lecture | 楼栋类型 |
| type_cn | string | 教学楼 | 中文类型 |
| area_m2 | float | 12000 | 建筑面积 |
| floors | int | 5 | 楼层数 |
| open_time | string | 08:00 | 开放时间 |
| close_time | string | 22:00 | 关闭时间 |
| capacity | int | 1200 | 最大容纳人数 |
| has_hvac | bool | true | 是否有空调系统 |
| has_ev_charger | bool | false | 是否有充电桩 |
| description | string | 主教学楼 | 描述 |

### 示例

```csv
building_id,name,type,type_cn,area_m2,floors,open_time,close_time,capacity,has_hvac,has_ev_charger,description
B001,Lecture Building,lecture,教学楼,12000,5,08:00,22:00,1200,true,false,主要教学楼
B002,Library,library,图书馆,18000,6,08:00,23:00,2000,true,false,图书馆与自习区
B003,Dining Hall,dining,食堂,8000,3,06:00,21:00,1500,true,false,餐饮建筑
B004,Dormitory A,dormitory,宿舍,20000,12,00:00,23:59,3000,false,false,学生宿舍
B005,Facility Building,facility,设施楼,6000,4,08:00,18:00,500,true,true,实验与设备用房
```

## 3. energy_hourly.csv：小时级用电表

### 用途

记录每栋楼每小时用电量。

### 字段

| 字段 | 类型 | 示例 | 说明 |
|---|---|---|---|
| timestamp | datetime | 2026-07-01 10:00:00 | 时间 |
| building_id | string | B001 | 楼栋编号 |
| electricity_kwh | float | 86.5 | 小时用电量 |
| power_kw | float | 86.5 | 平均功率，小时数据可近似等于 kWh |
| data_source | string | mock | 数据来源 |

### 示例

```csv
timestamp,building_id,electricity_kwh,power_kw,data_source
2026-07-01 10:00:00,B001,86.5,86.5,mock
2026-07-01 11:00:00,B001,91.2,91.2,mock
```

## 4. occupancy_hourly.csv：小时级占用率表

### 用途

记录每栋楼每小时占用人数与占用率。

### 字段

| 字段 | 类型 | 示例 | 说明 |
|---|---|---|---|
| timestamp | datetime | 2026-07-01 10:00:00 | 时间 |
| building_id | string | B001 | 楼栋编号 |
| occupancy_count | int | 640 | 占用人数 |
| occupancy_rate | float | 0.53 | 占用率，0-1 |
| data_source | string | mock | 数据来源 |

### 示例

```csv
timestamp,building_id,occupancy_count,occupancy_rate,data_source
2026-07-01 10:00:00,B001,640,0.53,mock
2026-07-01 22:00:00,B001,80,0.07,mock
```

## 5. emission_factor.csv：电力碳排因子表

### 用途

用于将用电量转换为碳排放量。

### 公式

```text
CO2_kg = electricity_kwh × factor_kg_per_kwh
```

### 字段

| 字段 | 类型 | 示例 | 说明 |
|---|---|---|---|
| factor_id | string | EF_CN_2022 | 因子编号 |
| region | string | 全国 | 区域 |
| year | int | 2022 | 年份 |
| factor_kg_per_kwh | float | 0.5366 | kgCO2/kWh |
| source | string | 生态环境部、国家统计局 | 来源 |
| note | string | 全国电力平均因子 | 备注 |

### 示例

```csv
factor_id,region,year,factor_kg_per_kwh,source,note
EF_CN_2022,全国,2022,0.5366,生态环境部和国家统计局,全国电力平均二氧化碳排放因子
EF_HUNAN_2022,湖南,2022,0.4900,生态环境部和国家统计局,湖南省电力平均二氧化碳排放因子
```

## 6. prediction_hourly.csv：预测结果表

### 用途

保存未来 24 小时预测结果。

### 字段

| 字段 | 类型 | 示例 | 说明 |
|---|---|---|---|
| timestamp | datetime | 2026-07-02 10:00:00 | 预测时间 |
| building_id | string | B001 | 楼栋编号 |
| predicted_kwh | float | 88.2 | 预测用电 |
| predicted_co2_kg | float | 47.3 | 预测碳排 |
| model_name | string | RandomForest | 模型名称 |
| model_version | string | v0.1 | 模型版本 |

## 7. anomaly.csv：异常识别结果表

### 用途

保存异常检测结果。

### 字段

| 字段 | 类型 | 示例 | 说明 |
|---|---|---|---|
| anomaly_id | string | A001 | 异常编号 |
| timestamp | datetime | 2026-07-01 22:00:00 | 异常时间 |
| building_id | string | B001 | 楼栋编号 |
| anomaly_type | string | low_occupancy_high_energy | 异常类型 |
| anomaly_type_cn | string | 低占用高用电 | 中文异常类型 |
| severity | string | high | 严重程度 |
| current_kwh | float | 72.5 | 当前用电 |
| baseline_kwh | float | 45.0 | 基准用电 |
| occupancy_rate | float | 0.08 | 占用率 |
| reason | string | 占用率低但用电显著高于历史均值 | 触发原因 |
| suggested_action | string | 建议提前关闭部分空调与照明 | 建议动作 |

## 8. scenario.csv：策略配置表

### 用途

定义低碳调度策略。

### 字段

| 字段 | 类型 | 示例 | 说明 |
|---|---|---|---|
| scenario_id | string | S001 | 策略编号 |
| name | string | 空调提前关闭 30 分钟 | 策略名称 |
| target_type | string | lecture | 适用建筑类型 |
| reduction_rate | float | 0.08 | 预计降低比例 |
| comfort_impact | string | low | 舒适度影响 |
| risk_level | string | medium | 执行风险 |
| description | string | 低占用时段提前关闭空调 | 说明 |

### 示例策略

| 策略编号 | 策略名称 | 适用对象 | 模拟逻辑 |
|---|---|---|---|
| S001 | 教学楼空调提前关闭 | 教学楼 | 低占用时段用电降低 5%-8% |
| S002 | 图书馆分区照明 | 图书馆 | 占用率低于 30% 时照明负荷降低 |
| S003 | 食堂非饭点待机优化 | 食堂 | 非饭点基础负荷降低 8%-12% |
| S004 | 宿舍洗衣 / 热水错峰 | 宿舍 | 晚高峰部分负荷后移 |
| S005 | 充电桩夜间错峰 | 设施楼 | 18:00-21:00 负荷转移至 23:00 后 |

## 9. report_summary.json：报告数据结构

### 示例

```json
{
  "report_date": "2026-07-01",
  "total_electricity_kwh": 18426.5,
  "total_co2_kg": 9888.0,
  "top_emitters": [
    {"building_id": "B004", "name": "Dormitory A", "co2_kg": 2800.5}
  ],
  "anomalies": [
    {"building_id": "B001", "type": "低占用高用电", "severity": "high"}
  ],
  "recommended_scenarios": [
    {
      "scenario_id": "S001",
      "name": "教学楼空调提前关闭 30 分钟",
      "saving_kwh": 36.4,
      "co2_reduction_kg": 19.5
    }
  ]
}
```

## 10. 数据处理顺序

1. 先生成 mock 数据；
2. 使用 mock 数据打通后端与前端；
3. 下载并清洗 I-BLEND；
4. 将 I-BLEND 聚合到小时级；
5. 映射到本项目的 `building_id`；
6. 替换 `energy_hourly.csv` 与 `occupancy_hourly.csv`；
7. 重新运行预测、异常识别和策略沙盘。
