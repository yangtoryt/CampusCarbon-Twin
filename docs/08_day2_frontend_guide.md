# 08 Day 2 前端启动指南

## 1. 复制文件

把本包中的 `frontend/` 文件夹复制到你的 `CampusCarbon-Twin/` 根目录。

最终结构：

```text
CampusCarbon-Twin/
├── backend/
├── frontend/
├── docs/
└── README.md
```

## 2. 保持后端运行

后端终端不要关闭，确保仍显示：

```text
Uvicorn running on http://127.0.0.1:8000
```

如果关闭了，重新进入 `backend` 并执行：

```powershell
.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload
```

## 3. 打开第二个 PowerShell

进入前端目录：

```powershell
cd C:\Users\yang\Desktop\CampusCarbon-Twin\frontend
```

## 4. 安装依赖

你之前的 `npm` 被 PowerShell 策略拦截过，所以建议用：

```powershell
npm.cmd install
```

如果下载慢，可以先设置淘宝镜像：

```powershell
npm.cmd config set registry https://registry.npmmirror.com
npm.cmd install
```

## 5. 启动前端

```powershell
npm.cmd run dev
```

看到类似输出：

```text
Local: http://127.0.0.1:5173/
```

然后浏览器打开：

```text
http://127.0.0.1:5173/
```

## 6. 验收标准

- 左侧菜单能显示 6 个页面；
- 首页能显示今日用电、今日碳排、异常数；
- 楼栋列表能显示 5 栋楼；
- 楼栋详情能显示曲线；
- 预测页面能显示未来 24 小时预测；
- 异常页面能显示异常列表；
- 策略沙盘能运行模拟并显示策略前后对比。

## 7. 常见问题

### 问题 1：前端页面空白

检查后端是否运行：

```text
http://127.0.0.1:8000/api/overview
```

### 问题 2：浏览器控制台出现 CORS

本后端已允许跨域。如果仍有问题，重启后端。

### 问题 3：npm install 慢

执行：

```powershell
npm.cmd config set registry https://registry.npmmirror.com
npm.cmd install
```

### 问题 4：端口 5173 被占用

改 `frontend/package.json` 的脚本端口，或关闭占用进程。

## 8. Day 2 完成标准

前端能打开并从 FastAPI 读取数据，说明 Day 2 完成。
