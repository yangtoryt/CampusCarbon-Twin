<template>
  <div class="page">
    <div class="page-title">校园碳总览</div>
    <div class="page-subtitle">展示校园今日用电、碳排放、异常数量和预计减碳潜力。</div>

    <el-alert
      v-if="error"
      :title="error"
      type="error"
      show-icon
      style="margin-bottom: 14px"
    />

    <div class="card-grid grid-4" v-loading="loading">
      <el-card class="metric-card">
        <div class="metric-label">今日总用电</div>
        <div class="metric-value">{{ overview.total_electricity_kwh || '-' }}<span class="metric-unit">kWh</span></div>
      </el-card>

      <el-card class="metric-card">
        <div class="metric-label">今日碳排放</div>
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
        <div class="chart-title">楼栋今日碳排排行</div>
        <div ref="rankChartRef" class="chart"></div>
      </el-card>

      <el-card class="chart-card">
        <div class="chart-title">预计优化潜力</div>
        <div class="kpi-row">
          <span class="kpi-chip">节电 {{ overview.estimated_saving_kwh || '-' }} kWh</span>
          <span class="kpi-chip">减碳 {{ overview.estimated_co2_reduction_kg || '-' }} kgCO₂</span>
        </div>
        <div class="explain-box" style="margin-top: 16px">
          当前 MVP 使用模拟校园数据。后续可替换为 I-BLEND 公开高校数据，或接入真实学校楼栋电表、占用率、课表与设备运行数据。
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
      data: sorted.map(item => item.type_cn)
    },
    yAxis: {
      type: 'value',
      name: 'kgCO₂'
    },
    series: [
      {
        name: '今日碳排',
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
    error.value = '无法连接后端。请确认 FastAPI 正在运行：http://127.0.0.1:8000'
    console.error(err)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>
