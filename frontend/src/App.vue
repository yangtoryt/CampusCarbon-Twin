<template>
  <el-container class="app-shell">
    <el-aside width="250px" class="sidebar">
      <div class="brand">
        <div class="brand-title">CampusCarbon Twin</div>
        <div class="brand-subtitle">校园碳数字孪生与调度沙盘</div>
      </div>

      <el-menu
        router
        :default-active="$route.path"
        background-color="#0f172a"
        text-color="#cbd5e1"
        active-text-color="#ffffff"
      >
        <el-menu-item index="/dashboard">校园碳总览</el-menu-item>
        <el-menu-item index="/buildings">楼栋列表</el-menu-item>
        <el-menu-item index="/building/B001">楼栋详情</el-menu-item>
        <el-menu-item index="/prediction">用电预测</el-menu-item>
        <el-menu-item index="/anomalies">异常识别</el-menu-item>
        <el-menu-item index="/scenario">策略沙盘</el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="topbar">
        <div>
          <strong>人流感知的校园碳数字孪生与用能调度优化平台</strong>
          <span class="topbar-tag">MVP 演示版</span>
        </div>
        <div class="api-status">
          后端：<span>http://127.0.0.1:8000</span>
        </div>
      </el-header>

      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
}

.sidebar {
  background: #0f172a;
  color: white;
  min-height: 100vh;
}

.brand {
  height: 86px;
  padding: 18px 18px 12px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
}

.brand-title {
  font-size: 18px;
  font-weight: 800;
  letter-spacing: 0.3px;
}

.brand-subtitle {
  font-size: 12px;
  color: #94a3b8;
  margin-top: 6px;
}

.topbar {
  background: #ffffff;
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.topbar-tag {
  margin-left: 10px;
  color: #2563eb;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 999px;
  font-size: 12px;
  padding: 3px 9px;
}

.api-status {
  color: #64748b;
  font-size: 13px;
}

.api-status span {
  color: #0f766e;
  font-weight: 700;
}

.main {
  padding: 0;
  background: #f3f6fb;
}
</style>
