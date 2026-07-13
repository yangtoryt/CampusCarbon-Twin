# 人流感知的校园碳数字孪生与用能调度优化平台

> CampusCarbon Twin：面向高校园区的碳数字孪生与用能调度沙盘

## 1. 项目简介

本项目面向高校园区建筑能耗管理与低碳运行需求，构建一个轻量化、可迁移、可展示的校园碳数字孪生平台。平台融合楼栋用电、建筑类型、占用率、校历与电力碳排因子，实现校园楼栋级用电与碳排可视化、未来 24 小时预测、异常识别、策略沙盘和低碳调度报告。

项目重点不是做“大而全”的通用 EMS，也不是做纯填报式碳核算平台，而是突出：

> 人流感知 + 用电预测 + 异常识别 + 策略沙盘 + 低碳报告

## 2. 技术栈

| 模块 | 技术 |
|---|---|
| 前端 | Vue 3 + Vite + Element Plus + ECharts |
| 后端 | FastAPI |
| 数据库 / 数据文件 | SQLite 预留，当前 MVP 使用 CSV |
| 数据处理 | Python + pandas |
| 可视化 | ECharts |

## 3. 功能页面

| 页面 | 路由 | 说明 |
|---|---|---|
| 校园碳总览 | `/dashboard` | 今日用电、碳排、峰值、异常和楼栋排行 |
| 楼栋列表 | `/buildings` | 5 类典型校园建筑状态 |
| 楼栋详情 | `/building/B001` | 用电、占用率、碳排曲线 |
| 用电预测 | `/prediction` | 未来 24 小时预测 |
| 异常识别 | `/anomalies` | 低占用高用电、夜间待机等异常 |
| 策略沙盘 | `/scenario` | 策略前后节电、减碳、削峰对比 |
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
python generate_mock_data.py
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
| `GET /api/buildings/{building_id}/predict` | 用电预测 |
| `GET /api/anomalies` | 异常列表 |
| `GET /api/scenarios` | 策略列表 |
| `POST /api/scenario/run` | 运行策略模拟 |
| `GET /api/report/weekly` | 周度低碳报告 |

## 6. 项目亮点

1. 从“碳看板”升级为“低碳策略沙盘”；
2. 结合占用率识别低占用高用电问题；
3. 支持空调、照明、食堂、宿舍、充电桩等策略模拟；
4. 先用 mock 数据和公开数据验证，后续可迁移接入真实高校数据。

## 7. 当前开发阶段

- Day 1：项目定位、文档、API 与数据结构设计；
- Day 2：mock 数据、FastAPI 后端、Vue 前端、6 个核心页面；
- Day 3：新增低碳调度报告页面，强化比赛展示闭环。
