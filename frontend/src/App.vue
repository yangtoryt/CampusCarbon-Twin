<template>
  <el-container class="app-shell">
    <el-aside width="250px" class="sidebar">
      <div class="brand">
        <div class="brand-title">CampusCarbon Twin</div>
        <div class="brand-subtitle">校园碳数字孪生与调度沙盘</div>
      </div>

      <el-menu
        router
        :default-active="activeMenu"
        :default-openeds="['energy', 'carbon', 'decision', 'output']"
        background-color="#0f172a"
        text-color="#cbd5e1"
        active-text-color="#ffffff"
      >
        <el-menu-item index="/dashboard">
          <span class="menu-code">01</span>校园能碳驾驶舱
        </el-menu-item>

        <el-sub-menu index="energy">
          <template #title><span class="menu-group-title">用能分析中心</span></template>
          <el-menu-item index="/buildings"><span class="menu-dot"></span>楼栋用能档案</el-menu-item>
          <el-menu-item index="/efficiency"><span class="menu-dot"></span>楼栋能效对标</el-menu-item>
          <el-menu-item index="/heatmap"><span class="menu-dot"></span>负荷热力图</el-menu-item>
          <el-menu-item index="/prediction"><span class="menu-dot"></span>用电预测</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="carbon">
          <template #title><span class="menu-group-title">碳核算与目标中心</span></template>
          <el-menu-item index="/carbon-ledger"><span class="menu-dot"></span>碳排放台账</el-menu-item>
          <el-menu-item index="/emission-factors"><span class="menu-dot"></span>排放因子证据</el-menu-item>
          <el-menu-item index="/carbon-targets"><span class="menu-dot"></span>碳目标情景</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="decision">
          <template #title><span class="menu-group-title">诊断与决策中心</span></template>
          <el-menu-item index="/anomalies"><span class="menu-dot"></span>异常诊断</el-menu-item>
          <el-menu-item index="/alert-statistics"><span class="menu-dot"></span>告警统计</el-menu-item>
          <el-menu-item index="/scenario"><span class="menu-dot"></span>多策略比较</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="output">
          <template #title><span class="menu-group-title">成果输出中心</span></template>
          <el-menu-item index="/report"><span class="menu-dot"></span>低碳报告</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="topbar">
        <div>
          <strong>人流感知的校园碳数字孪生与用能调度优化平台</strong>
          <span class="topbar-tag">{{ caseActive ? '案例分析中' : '公开实测数据原型' }}</span>
        </div>
        <div class="api-status">
          数据：<span>I-BLEND 小时级子集</span>
        </div>
      </el-header>

      <CaseGuide v-if="caseActive" />

      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import CaseGuide from './components/CaseGuide.vue'
import { isCaseStudyActive } from './config/caseStudy'

const route = useRoute()
const caseActive = computed(() => isCaseStudyActive(route))
const activeMenu = computed(() => route.path.startsWith('/building/') ? '/buildings' : route.path)
</script>

<style scoped>
.app-shell { min-height: 100vh; }
.sidebar { background: #0f172a; color: white; min-height: 100vh; }
.brand { height: 86px; padding: 18px 18px 12px; border-bottom: 1px solid rgba(255,255,255,0.08); }
.brand-title { font-size: 18px; font-weight: 800; letter-spacing: 0.3px; }
.brand-subtitle { font-size: 12px; color: #94a3b8; margin-top: 6px; }
.sidebar :deep(.el-menu) { border-right: 0; }
.sidebar :deep(.el-sub-menu__title) { height: 48px; }
.sidebar :deep(.el-menu-item) { height: 44px; }
.sidebar :deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, rgba(37,99,235,0.95), rgba(37,99,235,0.58)) !important;
  border-right: 3px solid #93c5fd;
}
.menu-code {
  display: inline-block;
  flex: 0 0 26px;
  width: 26px;
  margin-right: 10px;
  color: #93c5fd;
  font-size: 10px;
  font-weight: 800;
  line-height: 1;
  text-align: center;
}
.menu-group-title { color: #94a3b8; font-size: 12px; font-weight: 700; letter-spacing: 0.08em; }
.menu-dot { width: 6px; height: 6px; margin-right: 10px; border-radius: 50%; background: #64748b; }
.el-menu-item.is-active .menu-dot { background: #ffffff; }
.topbar { background: #ffffff; border-bottom: 1px solid #e5e7eb; display: flex; align-items: center; justify-content: space-between; }
.topbar-tag { margin-left: 10px; color: #2563eb; background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 999px; font-size: 12px; padding: 3px 9px; }
.api-status { color: #64748b; font-size: 13px; }
.api-status span { color: #0f766e; font-weight: 700; }
.main { padding: 0; background: #f3f6fb; }
</style>
