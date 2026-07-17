<template>
  <div class="page">
    <div class="page-title">校园碳总览</div>
    <div class="page-subtitle">展示所选原型数据日的实测用电、情景碳排、规则异常和策略估算。</div>

    <el-alert
      v-if="error"
      :title="error"
      type="error"
      show-icon
      style="margin-bottom: 14px"
    />

    <el-alert
      v-if="overview.dataset"
      class="source-note"
      type="info"
      :closable="false"
      show-icon
      :title="`${overview.dataset.dataset_name}｜数据日 ${overview.date}`"
      description="用电来自印度 IIIT-D 的 I-BLEND 公开实测数据；碳排按湖南 2022 电力因子作迁移情景换算，不代表 IIIT-D 历史真实碳排，也不是参赛学校现场数据。"
    />

    <div class="card-grid grid-4" v-loading="loading">
      <el-card class="metric-card">
        <div class="metric-label">原型数据日总用电</div>
        <div class="metric-value">{{ overview.total_electricity_kwh || '-' }}<span class="metric-unit">kWh</span></div>
      </el-card>

      <el-card class="metric-card">
        <div class="metric-label">湖南迁移情景碳排</div>
        <div class="metric-value">{{ overview.total_co2_ton || '-' }}<span class="metric-unit">tCO₂</span></div>
      </el-card>

      <el-card class="metric-card">
        <div class="metric-label">峰值负荷 / 时间</div>
        <div class="metric-value">{{ overview.peak_power_kw || '-' }}<span class="metric-unit">kW</span></div>
        <div class="metric-label">峰值时间：{{ overview.peak_time || '-' }}</div>
      </el-card>

      <el-card class="metric-card">
        <div class="metric-label">异常楼栋事件</div>
        <div class="metric-value">{{ overview.anomaly_count ?? '-' }}<span class="metric-unit">条</span></div>
        <div class="metric-label">可选策略：{{ overview.recommended_scenario_count || '-' }} 个</div>
      </el-card>
    </div>

    <div class="card-grid grid-3">
      <el-card class="chart-card" style="grid-column: span 2">
        <div class="chart-title">楼栋数据日情景碳排排行</div>
        <div ref="rankChartRef" class="chart"></div>
      </el-card>

      <el-card class="chart-card">
        <div class="chart-title">预计优化潜力</div>
        <div class="kpi-row">
          <span class="kpi-chip">节电 {{ overview.estimated_saving_kwh || '-' }} kWh</span>
          <span class="kpi-chip">减碳 {{ overview.estimated_co2_reduction_kg || '-' }} kgCO₂</span>
        </div>
        <div class="explain-box" style="margin-top: 16px">
          {{ overview.estimate_basis }}。当前已完成公开实测数据的原型验证；接入目标学校电表、人流、课表和设备数据后，才可进行本校碳核算与策略实证。
        </div>

        <el-table :data="anomalies.slice(0, 4)" style="margin-top: 16px" size="small">
          <el-table-column prop="building_name" label="异常楼栋" />
          <el-table-column prop="anomaly_type_cn" label="类型" />
          <el-table-column label="等级" width="70">
            <template #default="{ row }">
              <span :class="row.severity === 'high' ? 'status-high' : 'status-warning'">{{ row.severity }}</span>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getOverview, getBuildings, getAnomalies } from '../api'

const loading = ref(false)
const error = ref('')
const overview = ref({})
const buildings = ref([])
const anomalies = ref([])
const rankChartRef = ref(null)

function renderRankChart() {
  if (!rankChartRef.value || buildings.value.length === 0) return
  const chart = echarts.init(rankChartRef.value)
  const sorted = [...buildings.value].sort((a, b) => b.today_co2_kg - a.today_co2_kg)

  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 70, right: 24, top: 30, bottom: 50 },
    xAxis: {
      type: 'category',
      data: sorted.map(item => item.name)
    },
    yAxis: {
      type: 'value',
      name: 'kgCO₂'
    },
    series: [
      {
        name: '数据日情景碳排',
        type: 'bar',
        data: sorted.map(item => item.today_co2_kg),
        barWidth: 32
      }
    ]
  })
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    overview.value = await getOverview()
    buildings.value = await getBuildings()
    anomalies.value = await getAnomalies()
    await nextTick()
    renderRankChart()
  } catch (err) {
    error.value = '数据服务暂不可用，请确认后端已启动。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>
