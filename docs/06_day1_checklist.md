# 06 Day 1 检查清单

## 1. 已确定事项

| 事项 | 状态 |
|---|---|
| 项目名称 | 人流感知的校园碳数字孪生与用能调度优化平台 |
| 技术栈 | Vue 3 + FastAPI + SQLite |
| 核心页面数量 | 6 个 |
| 数据路线 | 先 mock，后 I-BLEND，最后预留真实校园接入 |
| 申报书模板 | 已获取 |
| 项目定位 | 校园碳数字孪生 + 用能策略沙盘 |

## 2. 今日必须完成

### 本地环境检查

在 PowerShell 中执行：

```powershell
python --version
node --version
git --version
```

如果 `npm --version` 被 PowerShell 策略拦截，可先执行：

```powershell
npm.cmd --version
```

或者临时允许当前 PowerShell 会话运行本地脚本：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
npm --version
```

说明：`-Scope Process` 只影响当前终端窗口，关闭窗口后失效。

### 建立项目目录

```text
CampusCarbon-Twin/
├── backend/
├── frontend/
├── data/
├── docs/
└── README.md
```

### 放入启动文档

将本压缩包中的以下文件复制到项目中：

```text
README.md
docs/01_project_overview.md
docs/02_data_schema.md
docs/03_api_design.md
docs/04_proposal_draft.md
docs/05_video_script.md
docs/06_day1_checklist.md
```

## 3. 下一步：Day 2

Day 2 目标：

1. 生成 mock 数据；
2. 搭建 FastAPI 最小后端；
3. 搭建 Vue 3 前端；
4. 打通 `/api/overview`；
5. 首页显示真实 JSON 数据。

## 4. Day 2 预期文件

```text
backend/
├── main.py
├── requirements.txt
├── data/
│   ├── building.csv
│   ├── energy_hourly.csv
│   ├── occupancy_hourly.csv
│   ├── emission_factor.csv
│   └── scenario.csv

frontend/
├── src/
│   ├── App.vue
│   ├── router/
│   ├── views/
│   │   ├── Dashboard.vue
│   │   ├── Buildings.vue
│   │   ├── BuildingDetail.vue
│   │   ├── Prediction.vue
│   │   ├── Anomalies.vue
│   │   └── Scenario.vue
│   └── api/
│       └── index.js
```

## 5. 不要提前做

| 暂不做 | 原因 |
|---|---|
| 登录权限 | 与比赛展示关系弱 |
| 3D 地图 | 消耗时间 |
| 真实 MQTT | 技术风险高 |
| 碳交易 | 偏离主线 |
| 产品碳足迹 | 不适合校园平台 |
| 大量模型调参 | MVP 阶段不需要 |

## 6. 完成标准

Day 1 完成标准：

- 项目文件夹存在；
- 启动文档放入项目；
- 团队能理解项目主线；
- 技术栈不再摇摆；
- 6 个页面不再增加；
- 明天可以直接开始写代码。
