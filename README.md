# 人流感知的校园碳数字孪生与用能调度优化平台

> CampusCarbon Twin：面向高校园区的碳数字孪生与用能调度沙盘

## 1. 项目简介

本项目面向高校园区建筑能耗管理与低碳运行需求，构建一个轻量化、可迁移、可展示的校园碳数字孪生原型。当前版本接入 I-BLEND 公开校园实测用电、Wi-Fi 设备占用数据和校历，结合楼栋类型与情景电力碳排因子，实现校园能碳驾驶舱、楼栋能效对标、负荷热力图、碳排放台账、因子证据、告警统计、碳目标情景、未来 24 小时可解释基线预测、多策略比较和低碳调度报告。

项目重点不是做“大而全”的通用 EMS，也不是做纯填报式碳核算平台，而是突出：

> 人流感知 + 能效对标 + 可追溯碳核算 + 异常识别 + 目标情景 + 低碳报告

## 2. 技术栈

| 模块 | 技术 |
|---|---|
| 前端 | Vue 3 + Vite + Element Plus + ECharts |
| 后端 | FastAPI |
| 数据文件 | 可追溯 CSV + JSON 元数据（原始大文件不入库） |
| 数据处理 | Python + pandas |
| 可视化 | ECharts |

## 3. 功能页面

| 页面 | 路由 | 说明 |
|---|---|---|
| 校园能碳驾驶舱 | `/dashboard` | 数据日用电、情景碳排、校园峰值、异常、排行和小时热力图 |
| 案例分析 | `/dashboard?case=iblend-dining-20171012` | 从餐饮楼异常证据进入楼栋分析、策略比较和结果报告 |
| 楼栋用能档案 | `/buildings` | I-BLEND 7 栋校园建筑状态 |
| 楼栋详情 | `/building/B001` | 实测用电与相对占用指数曲线 |
| 楼栋能效对标 | `/efficiency` | 完整 19 天窗口的单位面积用电、相关性和异常对标 |
| 负荷热力图 | `/heatmap` | 7 栋楼 × 24 小时用电、占用和情景碳排分布 |
| 碳排放台账 | `/carbon-ledger` | 范围2外购电力迁移情景的日—楼栋台账、趋势和构成 |
| 排放因子证据 | `/emission-factors` | 因子数值、官方文件、版本、核验日期和适用边界 |
| 用电预测 | `/prediction` | 未来 24 小时预测 |
| 异常识别 | `/anomalies` | 低占用高用电、夜间待机等异常 |
| 告警统计 | `/alert-statistics` | 完整窗口内规则触发趋势、等级、类型和楼栋分布 |
| 多策略比较 | `/scenario` | 同楼栋、同时段下最多 3 项策略的节电、减碳和削峰比较 |
| 碳目标情景 | `/carbon-targets` | 归一化基准、目标路径、减排杠杆贡献和缺口测算 |
| 低碳报告 | `/report` | 周度低碳调度报告与管理建议 |

## 4. 快速运行

### 4.1 克隆项目

```powershell
git clone https://github.com/yangtoryt/CampusCarbon-Twin.git
cd CampusCarbon-Twin
```

### 4.2 启动后端

```powershell
cd backend
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# 默认仓库已包含经过核验的 I-BLEND 小时级公开实测验证子集
python -m uvicorn main:app --reload
```

接口文档：

```text
http://127.0.0.1:8000/docs
```

### 4.3 启动前端

打开第二个 PowerShell：

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

前端地址：

```text
http://127.0.0.1:5173/
```

## 5. 关键接口

| 接口 | 说明 |
|---|---|
| `GET /api/overview` | 校园总览 |
| `GET /api/buildings` | 楼栋列表 |
| `GET /api/buildings/{building_id}` | 楼栋详情 |
| `GET /api/buildings/{building_id}/timeseries` | 楼栋时间序列 |
| `GET /api/analytics/load-heatmap` | 楼栋 × 小时负荷、占用和情景碳排矩阵 |
| `GET /api/analytics/efficiency` | 完整处理窗口的楼栋能效对标 |
| `GET /api/carbon/ledger` | 范围2外购电力迁移情景台账 |
| `GET /api/carbon/factors` | 排放因子版本和证据链 |
| `GET /api/buildings/{building_id}/predict` | 用电预测 |
| `GET /api/anomalies` | 异常列表 |
| `GET /api/alerts/statistics` | 多日规则触发统计 |
| `GET /api/scenarios` | 策略列表 |
| `POST /api/scenario/run` | 运行策略模拟 |
| `POST /api/carbon/targets/run` | 运行归一化碳目标情景 |
| `GET /api/report/weekly` | 周度低碳报告 |

## 6. 项目亮点

1. 从“碳看板”升级为“低碳策略沙盘”；
2. 结合 Wi-Fi 相对占用指数筛查低占用高用电问题；
3. 支持同一实测基准下最多 3 项策略的透明参数估算与横向比较；
4. 已完成 I-BLEND 公开实测数据的原型验证，并明确区分源数据、迁移情景碳排和待接入的目标校园数据。
5. 提供“开始”入口、案例引导流程、能效对标、负荷热力图和数据可信卡，固定参数可复核，同时保留普通自由浏览模式。
6. 将活动数据、官方排放因子、情景计算结果分层表达，并提供范围2台账、因子证据库和目标缺口测算。

## 7. 当前开发阶段

- Day 1：项目定位、文档、API 与数据结构设计；
- Day 2：模拟数据、FastAPI 后端、Vue 前端、6 个核心页面；
- Day 3：新增低碳调度报告页面，强化比赛展示闭环。
- 当前：接入 I-BLEND 小时级实测子集，加入数据溯源、质量报告、真实历史留出回测和输入边界校验。
- 当前扩展：完成分组导航、校园能碳驾驶舱、楼栋能效对标、负荷热力图和多策略比较。
- 第二批扩展：完成碳排放台账、排放因子证据库、告警统计和碳目标情景；不虚构范围1/3、工单闭环率或多年实测趋势。

## 8. I-BLEND 数据复现

公开原始能耗压缩包约 562 MiB，不提交到 Git。重新生成小时级子集：

```powershell
cd backend
python import_iblend.py --download
```

默认选取 `2017-10-04` 至 `2017-10-22` 的 19 个完整自然日，页面默认展示其中的高活动日 `2017-10-12`。导入脚本会核对 Figshare 公布的文件大小与 MD5，并在 `backend/data/iblend/data_quality.json` 中保存质量结果。

重要口径：

- I-BLEND 来自印度 IIIT-D，不是参赛学校的现场数据；
- `occupancy_rate` 在当前兼容接口中表示按楼栋历史 P95 归一化的 Wi-Fi **相对占用指数**，不等于真实人数占用率；
- 碳排使用湖南 2022 电力因子作迁移情景换算，不代表 IIIT-D 2017 年真实碳排；
- 湖南 2022 省级电力平均二氧化碳排放因子为 `0.4900 kgCO₂/kWh`，来源为生态环境部、国家统计局公告 2024 年第 33 号；
- 策略节电比例是原型参数，尚未经过设备控制实验验证。
- 碳目标路径以公开数据窗口归一化为指数 100，仅用于规划沙盘，不是参赛学校基准年盘查或统计预测。
