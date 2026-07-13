# 09 Day 3 更新包使用说明

## 1. 本次更新内容

新增“低碳报告”页面：

```text
/report
```

该页面调用后端已存在接口：

```text
GET /api/report/weekly
```

本次不需要修改后端，也不需要安装新的前端依赖。

## 2. 文件操作

把本更新包中的文件复制到项目根目录，覆盖或新增：

| 文件 | 操作 |
|---|---|
| README.md | 覆盖 |
| frontend/src/App.vue | 覆盖 |
| frontend/src/router/index.js | 覆盖 |
| frontend/src/views/Report.vue | 新增 |
| docs/09_day3_update_guide.md | 新增 |

## 3. 替换前停止终端

在前端终端按：

```text
Ctrl + C
```

在后端终端也按：

```text
Ctrl + C
```

如果提示 `Terminate batch job (Y/N)?`，输入 `Y`。

## 4. 替换后启动后端

```powershell
cd C:\Users\yang\Desktop\CampusCarbon-Twin\backend
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload
```

说明：`.venv` 已经存在，不需要重新创建虚拟环境，也不需要重新安装依赖。

## 5. 启动前端

```powershell
cd C:\Users\yang\Desktop\CampusCarbon-Twin\frontend
npm.cmd run dev
```

说明：本次没有新增依赖，不需要重新执行 `npm.cmd install`。

## 6. 测试地址

前端：

```text
http://127.0.0.1:5173/report
```

后端报告接口：

```text
http://127.0.0.1:8000/api/report/weekly
```

## 7. 页面验收标准

页面应显示：

- 统计周期；
- 本周总用电；
- 本周碳排放；
- 异常数量；
- 高碳排楼栋排行；
- 自动生成摘要；
- 推荐低碳调度动作；
- 面向比赛评审的三句话；
- 后续接入路径。

## 8. Git 提交

测试成功后执行：

```powershell
cd C:\Users\yang\Desktop\CampusCarbon-Twin
git status
git add README.md frontend/src/App.vue frontend/src/router/index.js frontend/src/views/Report.vue docs/09_day3_update_guide.md
git commit -m "feat: add low-carbon report page"
git push
```

## 9. 截图留档

新增截图：

```text
docs/screenshots/07_report.png
```
