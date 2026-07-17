# 02 数据表与口径

## 1. 当前数据状态

当前默认数据目录为 `backend/data/iblend/`，数据来自 I-BLEND 公开数据集的小时级高完整性子集。原始 Figshare 压缩包不提交到 Git，由 `backend/import_iblend.py` 下载、校验和转换。

数据期为 `2017-10-04 00:00:00` 至 `2017-10-22 23:00:00`（Asia/Kolkata），包含 7 栋楼、456 个小时。数据许可为 CC0 1.0。

## 2. 核心口径

- `electricity_kwh`：一分钟实测功率在小时内取均值后乘以 1 小时得到；不是电表累计读数。
- `power_kw`：小时平均功率。
- `occupancy_count`：Wi-Fi 连接设备数的小时均值取整，不等于真实人数。
- `occupancy_rate`：为兼容现有 API 保留的字段名，实际含义是“相对占用指数”，即楼栋小时 Wi-Fi 设备数除以该楼栋全历史 P95，并截断到 0–1。
- `co2_kg`：后端按湖南 2022 电力排放因子进行迁移情景换算，不是 I-BLEND 源数据字段，也不代表 IIIT-D 2017 年真实碳排。
- `energy_coverage_rate` / `occupancy_coverage_rate`：原始小时数据覆盖率。导入默认要求分别不低于 0.90 和 5/6。

## 3. 文件清单

| 文件 | 粒度 | 关键字段 |
|---|---|---|
| `building.csv` | 每栋楼一行 | `building_id`、中英文名、类型、面积、楼层、HVAC、说明与来源 |
| `energy_hourly.csv` | 楼栋 × 小时 | `electricity_kwh`、`power_kw`、`energy_coverage_rate`、`data_source` |
| `occupancy_hourly.csv` | 楼栋 × 小时 | `occupancy_count`、`occupancy_rate`、`occupancy_coverage_rate`、`data_source` |
| `calendar.csv` | 每日 | `working_day`、`activity` |
| `emission_factor.csv` | 每个因子一行 | 地区、年份、数值、来源 URL、计算边界 |
| `scenario.csv` | 每个策略一行 | 目标楼栋类型、默认降幅、适用对象、风险和假设 |
| `dataset_metadata.json` | 数据集 | DOI、许可、处理规则、碳换算边界与限制 |
| `data_quality.json` | 数据集 / 楼栋 | 行数、重复、缺失、范围和覆盖率检查 |

## 4. 楼栋映射

| 编号 | 中文名 | I-BLEND 原始名 | 类型 |
|---|---|---|---|
| B001 | 学术楼 | Academic Building | academic |
| B002 | 教学楼 | Lecture Building | lecture |
| B003 | 图书馆 | Library Building | library |
| B004 | 设施楼 | Facilities Building | facility |
| B005 | 餐饮楼 | Dining Building / Mess | dining |
| B006 | 男生宿舍 | Boys Dormitory | dormitory |
| B007 | 女生宿舍 | Girls Dormitory | dormitory |

宿舍原始数据分别记录主供电和 UPS。导入时只有两个通道在同一分钟均有读数才进行求和，避免把缺失通道误当成零。

## 5. 预测与异常

预测模型为“前一天同小时 60% + 近 7 天同小时均值 40%”的可解释基线。MAE/MAPE 由滚动历史留出数据动态计算；每个时点只使用此前数据，避免未来信息泄漏。接近零的实测值不进入 MAPE 分母；若非零样本少于 24 个或评估样本的 20%，MAPE 返回 `null`，避免小样本比例误导。

异常基线使用该楼栋历史同小时中位数，并同时要求相对增幅和最小绝对增量。相对占用指数只用于筛查，不能替代现场确认。

## 6. 策略沙盘边界

策略必须与楼栋 `type` 一致，`reduction_rate` 允许范围为 0–0.30。当前结果属于基于固定降幅的原型情景估算，不包含设备动态、反弹负荷、控制安全约束或现场节能量核证。
