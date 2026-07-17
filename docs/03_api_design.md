# 03 API 设计

统一响应：

```json
{"code": 0, "message": "success", "data": {}}
```

## 1. 数据与总览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/dataset` | 数据来源、DOI、许可、处理口径、碳换算边界和限制 |
| GET | `/api/overview?date=YYYY-MM-DD` | 原型数据日总览；默认取数据集最后一天 |
| GET | `/api/buildings?date=YYYY-MM-DD` | 7 栋楼在指定数据日的汇总 |

`date` 必须采用 `YYYY-MM-DD` 且位于数据范围内。无效格式或越界返回 HTTP 422，不会自动回退到未来日期。

## 2. 楼栋

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/buildings/{building_id}` | 楼栋元数据和数据日统计 |
| GET | `/api/buildings/{building_id}/timeseries` | 小时序列及源覆盖率 |

时间序列可传 `start`、`end`，使用数据源本地时间且不带时区后缀。必须满足 `start < end`、不超过 31 天且不越过数据边界。

## 3. 预测

`GET /api/buildings/{building_id}/predict?horizon=24`

- `horizon` 范围：1–168 小时；
- 模型：`WeightedSameHourBaseline`；
- 指标：真实历史滚动留出 MAE/MAPE、样本数和评估区间；
- 预测碳排为湖南迁移情景换算。

## 4. 异常

`GET /api/anomalies?date=YYYY-MM-DD&building_id=B001&severity=high`

支持按日期、楼栋和 `medium` / `high` 过滤。规则输出当前实测用电、历史同小时中位数、相对占用指数、原因和人工复核建议。

## 5. 策略沙盘

`POST /api/scenario/run`

```json
{
  "building_id": "B002",
  "scenario_id": "S001",
  "params": {"reduction_rate": 0.08}
}
```

- 策略 `target_type` 必须与楼栋类型一致；
- `reduction_rate` 范围为 0–0.30；
- 自定义时段必须在数据范围内且不超过 7 天；
- 输出明确标注“基于情景参数的原型估算”、适用对象、计算假设和碳换算警告。

## 6. 周报

`GET /api/report/weekly`

统计数据集最后 7 个自然日。异常数为 7 天逐日检测结果之和，不再用最后一天异常冒充周统计。推荐动作的节电减碳值仍为透明的 4% 周期潜力假设，尚未经过真实控制实验验证。
