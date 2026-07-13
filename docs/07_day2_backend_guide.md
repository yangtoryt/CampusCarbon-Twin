# 07 Day 2 后端启动指南

## 1. 复制文件

把本包中的 `backend/` 文件夹复制到你的 `CampusCarbon-Twin/` 根目录下。

最终结构应为：

```text
CampusCarbon-Twin/
├── backend/
│   ├── main.py
│   ├── generate_mock_data.py
│   ├── requirements.txt
│   ├── services/
│   └── data/
├── docs/
└── README.md
```

## 2. 进入后端目录

```powershell
cd 你的路径\CampusCarbon-Twin\backend
```

## 3. 创建虚拟环境

```powershell
python -m venv .venv
```

## 4. 激活虚拟环境

PowerShell：

```powershell
.venv\Scripts\Activate.ps1
```

如果 PowerShell 拦截，可以用：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

或者直接用 CMD：

```cmd
.venv\Scripts\activate.bat
```

## 5. 安装依赖

```powershell
python -m pip install -r requirements.txt
```

如果速度慢，可用清华源：

```powershell
python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 6. 生成 mock 数据

```powershell
python generate_mock_data.py
```

成功后会看到：

```text
building.csv
energy_hourly.csv
occupancy_hourly.csv
emission_factor.csv
scenario.csv
```

## 7. 启动后端

```powershell
python -m uvicorn main:app --reload
```

看到类似输出即可：

```text
Uvicorn running on http://127.0.0.1:8000
```

## 8. 浏览器测试

打开：

```text
http://127.0.0.1:8000/docs
```

再测试：

```text
http://127.0.0.1:8000/api/overview
http://127.0.0.1:8000/api/buildings
http://127.0.0.1:8000/api/anomalies
http://127.0.0.1:8000/api/scenarios
```

## 9. Day 2 完成标准

- `python generate_mock_data.py` 可以成功生成数据；
- `python -m uvicorn main:app --reload` 可以启动；
- `/api/overview` 能返回 JSON；
- `/api/buildings` 能看到 5 栋楼；
- `/api/anomalies` 至少能看到若干异常记录；
- `/api/scenario/run` 可以在 Swagger 文档里测试。

## 10. 下一步

后端跑通后，再搭 Vue 前端，先接入 `/api/overview`。
