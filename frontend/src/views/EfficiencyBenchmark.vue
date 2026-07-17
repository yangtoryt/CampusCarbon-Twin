<template>
  <div class="page benchmark-page">
    <div class="page-heading-row">
      <div>
        <div class="page-title">楼栋能效对标</div>
        <div class="page-subtitle">
          基于完整处理窗口比较 7 栋楼的日均单位面积用电、情景碳排强度、异常次数与占用—负荷同步性。
        </div>
      </div>
      <el-tag v-if="benchmark.window" effect="plain" size="large">
        {{ benchmark.window.start }}—{{ benchmark.window.end }} · {{ benchmark.window.days }} 个数据日
      </el-tag>
    </div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />
    <el-alert
      class="source-note"
      type="warning"
      :closable="false"
      show-icon
      title="对标结果是公开数据窗口内的相对诊断，不是国家或行业建筑能效等级认定"
      description="建筑用途、开放时段和设备构成不同，单位面积排序用于发现复核对象；相关系数只描述同步关系，不代表占用变化导致用电变化。"
    />

    <div class="card-grid grid-4" v-loading="loading">
      <el-card class="metric-card">
        <div class="metric-label">对标楼栋</div>
        <div class="metric-value">{{ benchmark.summary?.building_count ?? '-' }}<span class="metric-unit">栋</span></div>
        <div class="metric-caption">统一使用完整数据窗口</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">窗口总用电</div>
        <div class="metric-value">{{ formatNumber(benchmark.summary?.total_electricity_kwh) }}<span class="metric-unit">kWh</span></div>
        <div class="metric-caption">I-BLEND 实测小时用电汇总</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">单位面积中位值</div>
        <div class="metric-value">{{ formatNumber(benchmark.summary?.median_daily_intensity_kwh_m2, 4) }}<span class="metric-unit">kWh/(m²·d)</span></div>
        <div class="metric-caption">用于相对比较，不作为达标线</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">数据平均覆盖率</div>
        <div class="metric-value">{{ percent(benchmark.summary?.average_energy_coverage_rate) }}<span class="metric-unit">%</span></div>
        <div class="metric-caption">入选小时的原始读数覆盖</div>
      </el-card>
    </div>

    <div class="benchmark-grid">
      <el-card class="chart-card benchmark-main-chart">
        <div class="chart-title">日均单位面积用电排行</div>
        <div class="chart-subtitle">统计窗口总用电 ÷ 数据日数 ÷ 建筑面积 · kWh/(m²·d)</div>
        <div ref="intensityChartRef" class="chart"></div>
      </el-card>

      <el-card class="chart-card benchmark-correlation-chart">
        <div class="chart-title">占用—负荷相关系数</div>
        <div class="chart-subtitle">每栋楼 {{ benchmark.window?.hours || '-' }} 个小时样本 · Pearson r</div>
        <div ref="correlationChartRef" class="chart"></div>
      </el-card>
    </div>

    <el-card class="chart-card methodology-card">
      <div class="chart-title">对标口径</div>
      <div class="method-grid">
        <div><span>强度指标</span><strong>{{ benchmark.methodology?.intensity || '-' }}</strong></div>
        <div><span>同步性指标</span><strong>{{ benchmark.methodology?.correlation || '-' }}</strong></div>
        <div><span>排序边界</span><strong>{{ benchmark.methodology?.ranking || '-' }}</strong></div>
      </div>
    </el-card>

    <el-card class="chart-card">
      <div class="panel-heading">
        <div>
          <div class="chart-title">楼栋对标明细</div>
          <div class="chart-subtitle">精确值用于复核，排行用于定位重点对象</div>
        </div>
        <el-button type="primary" plain @click="$router.push('/heatmap')">查看小时结构</el-button>
      </div>
      <el-table :data="benchmark.buildings || []" border stripe size="small" style="margin-top: 14px">
        <el-table-column prop="intensity_rank" label="排名" width="66" />
        <el-table-column prop="name" label="楼栋" width="100" fixed />
        <el-table-column prop="type_cn" label="类型" width="92" />
        <el-table-column prop="area_m2" label="面积 m²" width="100" sortable />
        <el-table-column prop="average_daily_electricity_kwh" label="日均用电 kWh" width="130" sortable />
        <el-table-column prop="daily_electricity_intensity_kwh_m2" label="日均强度 kWh/(m²·d)" min-width="165" sortable />
        <el-table-column prop="daily_carbon_intensity_kg_m2" label="情景碳强度 kgCO₂/(m²·d)" min-width="185" sortable />
        <el-table-column prop="peak_power_kw" label="峰值 kW" width="105" sortable />
        <el-table-column label="占用—负荷 r" width="115" sortable :sort-method="correlationSort">
          <template #default="{ row }">{{ correlation(row.occupancy_load_correlation) }}</template>
        </el-table-column>
        <el-table-column prop="anomaly_count" label="窗口异常数" width="110" sortable />
        <el-table-column label="相对中位值" width="125">
          <template #default="{ row }">
            <el-tag :type="row.relative_to_median_pct > 20 ? 'warning' : 'info'" effect="plain">
              {{ signedPercent(row.relative_to_median_pct) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="105" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="$router.push(`/building/${row.building_id}`)">查看楼栋</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { getEfficiencyBenchmark } from '../api'

const benchmark = ref({ buildings: [] })
const loading = ref(false)
const error = ref('')
const intensityChartRef = ref(null)
const correlationChartRef = ref(null)
const charts = []

function formatNumber(value, digits = 2) {
  return value === null || value === undefined
    ? '-'
    : Number(value).toLocaleString('zh-CN', { maximumFractionDigits: digits })
}

function percent(value) {
  return value === null || value === undefined ? '-' : (Number(value) * 100).toFixed(1)
}

function correlation(value) {
  return value === null || value === undefined ? 'N/A' : Number(value).toFixed(2)
}

function signedPercent(value) {
  if (value === null || value === undefined) return 'N/A'
  return `${value > 0 ? '+' : ''}${Number(value).toFixed(1)}%`
}

function correlationSort(left, right) {
  return (left.occupancy_load_correlation ?? -2) - (right.occupancy_load_correlation ?? -2)
}

function renderIntensityChart() {
  if (!intensityChartRef.value || !benchmark.value.buildings?.length) return
  const chart = echarts.init(intensityChartRef.value)
  charts.push(chart)
  const rows = benchmark.value.buildings
  chart.setOption({
    color: ['#2563eb'],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, valueFormatter: value => `${value} kWh/(m²·d)` },
    grid: { left: 86, right: 38, top: 28, bottom: 44 },
    xAxis: { type: 'value', min: 0, name: 'kWh/(m²·d)', splitLine: { lineStyle: { color: '#e2e8f0' } } },
    yAxis: { type: 'category', inverse: true, data: rows.map(item => item.name) },
    series: [{
      type: 'bar',
      barWidth: 20,
      data: rows.map(item => item.daily_electricity_intensity_kwh_m2),
      label: { show: true, position: 'right', formatter: params => Number(params.value).toFixed(4) },
      itemStyle: { borderRadius: [0, 5, 5, 0] },
      markLine: {
        symbol: 'none',
        label: { formatter: '中位值', color: '#92400e' },
        lineStyle: { color: '#d97706', type: 'dashed', width: 2 },
        data: [{ xAxis: benchmark.value.summary.median_daily_intensity_kwh_m2 }]
      }
    }]
  })
}

function renderCorrelationChart() {
  if (!correlationChartRef.value || !benchmark.value.buildings?.length) return
  const chart = echarts.init(correlationChartRef.value)
  charts.push(chart)
  const rows = benchmark.value.buildings
  const hasNegativeValue = rows.some(item => item.occupancy_load_correlation < 0)
  chart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 86, right: 28, top: 28, bottom: 44 },
    xAxis: { type: 'value', min: hasNegativeValue ? -1 : 0, max: 1, name: 'r', splitLine: { lineStyle: { color: '#e2e8f0' } } },
    yAxis: { type: 'category', inverse: true, data: rows.map(item => item.name) },
    series: [{
      type: 'bar',
      barWidth: 18,
      data: rows.map(item => ({
        value: item.occupancy_load_correlation,
        itemStyle: { color: item.occupancy_load_correlation >= 0 ? '#2563eb' : '#d97706', borderRadius: [0, 5, 5, 0] }
      })),
      label: { show: true, position: 'right', formatter: params => params.value === null ? 'N/A' : Number(params.value).toFixed(2) },
      markLine: { symbol: 'none', silent: true, lineStyle: { color: '#475569', width: 1 }, data: [{ xAxis: 0 }] }
    }]
  })
}

function resizeCharts() {
  charts.forEach(chart => chart.resize())
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    benchmark.value = await getEfficiencyBenchmark()
    await nextTick()
    renderIntensityChart()
    renderCorrelationChart()
  } catch (err) {
    error.value = err.response?.data?.detail || '能效对标数据加载失败，请确认后端数据服务已启动。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  window.addEventListener('resize', resizeCharts)
  loadData()
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeCharts)
  charts.forEach(chart => chart.dispose())
})
</script>

<style scoped>
.benchmark-page { max-width: 1680px; margin: 0 auto; }
.page-heading-row, .panel-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }
.metric-caption { margin-top: 8px; color: #94a3b8; font-size: 12px; }
.benchmark-grid { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr); gap: 14px; }
.chart-subtitle { margin-top: -7px; color: #64748b; font-size: 12px; }
.methodology-card { border-left: 4px solid #2563eb; }
.method-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.method-grid > div { padding: 13px; border-radius: 10px; background: #f8fafc; }
.method-grid span, .method-grid strong { display: block; }
.method-grid span { color: #64748b; font-size: 12px; }
.method-grid strong { margin-top: 7px; color: #334155; font-size: 13px; line-height: 1.65; }
@media (max-width: 1200px) {
  .benchmark-grid { grid-template-columns: 1fr; }
  .method-grid { grid-template-columns: 1fr; }
}
@media (max-width: 800px) {
  .page-heading-row, .panel-heading { flex-direction: column; }
}
</style>
