<template>
  <div class="page heatmap-page">
    <div class="page-heading-row">
      <div>
        <div class="page-title">负荷热力图</div>
        <div class="page-subtitle">按楼栋和小时查看实测用电、相对占用指数与情景碳排的二维分布。</div>
      </div>
      <div class="page-controls screen-only">
        <el-date-picker
          v-model="selectedDate"
          type="date"
          value-format="YYYY-MM-DD"
          format="YYYY-MM-DD"
          :disabled-date="disabledDate"
          :clearable="false"
          @change="loadData"
        />
        <el-segmented v-model="selectedMetric" :options="metricOptions" @change="renderHeatmap" />
      </div>
    </div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />
    <el-alert
      class="source-note"
      type="info"
      :closable="false"
      show-icon
      :title="`${heatmap.date_label || '原型数据日'} ${heatmap.date || '-'}｜I-BLEND 7 栋楼 × 24 小时`"
      description="热力图展示历史公开实测窗口，不是实时监控；相对占用指数来自 Wi-Fi 连接设备数归一化，不等于真实人数。"
    />

    <div class="card-grid grid-4" v-loading="loading">
      <el-card class="metric-card">
        <div class="metric-label">校园数据日用电</div>
        <div class="metric-value">{{ formatNumber(dayElectricity) }}<span class="metric-unit">kWh</span></div>
        <div class="metric-caption">7 栋楼小时用电合计</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">校园峰值小时</div>
        <div class="metric-value">{{ peakHourLabel }}<span class="metric-unit">时</span></div>
        <div class="metric-caption">{{ formatNumber(peakHour?.electricity_kwh) }} kWh</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">最高负荷楼栋</div>
        <div class="metric-value text-metric">{{ highestBuilding?.name || '-' }}</div>
        <div class="metric-caption">单小时最高 {{ formatNumber(highestBuilding?.maximum) }} kWh</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">占用—负荷同步性</div>
        <div class="metric-value">{{ correlationText }}<span class="metric-unit">r</span></div>
        <div class="metric-caption">24 个校园小时聚合样本，仅表示相关</div>
      </el-card>
    </div>

    <el-card class="chart-card main-heatmap-card">
      <div class="panel-heading">
        <div>
          <div class="chart-title">{{ selectedMetricDefinition.title }}</div>
          <div class="chart-subtitle">{{ selectedMetricDefinition.subtitle }}</div>
        </div>
        <el-tag effect="plain">{{ selectedMetricDefinition.unit }}</el-tag>
      </div>
      <div ref="heatmapChartRef" class="large-heatmap"></div>
    </el-card>

    <div class="analysis-grid">
      <el-card class="chart-card">
        <div class="chart-title">校园负荷与占用时序对应</div>
        <div class="chart-subtitle">两项指标分别以本日峰值归一化为 100；用于观察时序同步，不表示因果</div>
        <div ref="couplingChartRef" class="chart"></div>
      </el-card>

      <el-card class="chart-card key-hours-card">
        <div class="chart-title">高负荷时段</div>
        <div class="chart-subtitle">按校园小时用电从高到低列出前 6 个时段</div>
        <el-table :data="keyHours" size="small" style="margin-top: 14px">
          <el-table-column label="时间" width="82">
            <template #default="{ row }">{{ hourLabel(row.hour) }}</template>
          </el-table-column>
          <el-table-column prop="electricity_kwh" label="用电 kWh" sortable />
          <el-table-column label="相对占用" width="105">
            <template #default="{ row }">{{ (row.occupancy_rate * 100).toFixed(1) }}%</template>
          </el-table-column>
          <el-table-column prop="co2_kg" label="情景碳排 kgCO₂" min-width="130" />
        </el-table>
      </el-card>
    </div>

    <el-card class="chart-card definition-card">
      <div class="chart-title">指标来源与边界</div>
      <div class="definition-grid">
        <div v-for="(definition, key) in heatmap.metric_definitions" :key="key">
          <span>{{ metricName(key) }}</span><strong>{{ definition }}</strong>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { getLoadHeatmap } from '../api'

const selectedDate = ref('2017-10-12')
const selectedMetric = ref('electricity_kwh')
const heatmap = ref({ rows: [], campus_hourly: [], metric_definitions: {} })
const loading = ref(false)
const error = ref('')
const heatmapChartRef = ref(null)
const couplingChartRef = ref(null)
let heatmapChart = null
let couplingChart = null

const metricOptions = [
  { label: '实测用电', value: 'electricity_kwh' },
  { label: '相对占用', value: 'occupancy_rate' },
  { label: '情景碳排', value: 'co2_kg' }
]
const metricDefinitions = {
  electricity_kwh: { title: '楼栋 × 小时实测用电热力图', subtitle: 'I-BLEND 智能电表小时用电', unit: 'kWh', digits: 2 },
  occupancy_rate: { title: '楼栋 × 小时相对占用热力图', subtitle: 'Wi-Fi 连接设备数归一化指数，不等于真实人数', unit: '%', digits: 1 },
  co2_kg: { title: '楼栋 × 小时情景碳排热力图', subtitle: '实测用电 × 湖南 2022 电力排放因子', unit: 'kgCO₂', digits: 2 }
}
const selectedMetricDefinition = computed(() => metricDefinitions[selectedMetric.value])
const dayElectricity = computed(() => heatmap.value.summary?.total_electricity_kwh)
const peakHour = computed(() => [...heatmap.value.campus_hourly].sort((a, b) => b.electricity_kwh - a.electricity_kwh)[0])
const peakHourLabel = computed(() => peakHour.value ? String(peakHour.value.hour).padStart(2, '0') : '-')
const keyHours = computed(() => [...heatmap.value.campus_hourly].sort((a, b) => b.electricity_kwh - a.electricity_kwh).slice(0, 6))
const highestBuilding = computed(() => heatmap.value.rows
  .map(row => ({ name: row.name, maximum: Math.max(...row.values.map(item => Number(item.electricity_kwh || 0))) }))
  .sort((a, b) => b.maximum - a.maximum)[0])
const correlationText = computed(() => {
  const value = heatmap.value.occupancy_load_correlation
  return value === null || value === undefined ? 'N/A' : Number(value).toFixed(2)
})

function formatNumber(value) {
  return value === null || value === undefined ? '-' : Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 2 })
}

function hourLabel(hour) {
  return `${String(hour).padStart(2, '0')}:00`
}

function metricName(key) {
  return metricDefinitions[key]?.title.replace('楼栋 × 小时', '').replace('热力图', '') || key
}

function disabledDate(time) {
  const range = heatmap.value.available_date_range
  if (!range) return false
  const day = new Date(time.getFullYear(), time.getMonth(), time.getDate()).getTime()
  return day < new Date(`${range.start}T00:00:00`).getTime() || day > new Date(`${range.end}T00:00:00`).getTime()
}

function metricValue(item) {
  const value = item[selectedMetric.value]
  return selectedMetric.value === 'occupancy_rate' ? Number(value) * 100 : Number(value)
}

function renderHeatmap() {
  if (!heatmapChartRef.value || !heatmap.value.rows?.length) return
  if (!heatmapChart) heatmapChart = echarts.init(heatmapChartRef.value)
  const points = []
  heatmap.value.rows.forEach((row, rowIndex) => row.values.forEach(item => {
    if (item[selectedMetric.value] !== null) points.push([item.hour, rowIndex, metricValue(item)])
  }))
  const maximum = Math.max(...points.map(item => item[2]), 1)
  const definition = selectedMetricDefinition.value
  heatmapChart.setOption({
    tooltip: {
      formatter: params => `${heatmap.value.rows[params.value[1]].name}<br>${hourLabel(params.value[0])}<br>${Number(params.value[2]).toFixed(definition.digits)} ${definition.unit}`
    },
    grid: { left: 92, right: 92, top: 34, bottom: 56 },
    xAxis: { type: 'category', name: '小时', data: heatmap.value.hours.map(hour => String(hour).padStart(2, '0')), splitArea: { show: true } },
    yAxis: { type: 'category', data: heatmap.value.rows.map(item => item.name), splitArea: { show: true } },
    visualMap: {
      min: 0,
      max: maximum,
      calculable: true,
      orient: 'vertical',
      right: 8,
      top: 'middle',
      text: ['高', '低'],
      inRange: { color: ['#eff6ff', '#bfdbfe', '#60a5fa', '#2563eb', '#172554'] }
    },
    series: [{ type: 'heatmap', data: points, emphasis: { itemStyle: { borderColor: '#0f172a', borderWidth: 1 } } }]
  }, true)
}

function renderCouplingChart() {
  if (!couplingChartRef.value || !heatmap.value.campus_hourly?.length) return
  if (!couplingChart) couplingChart = echarts.init(couplingChartRef.value)
  const rows = heatmap.value.campus_hourly
  const maximumLoad = Math.max(...rows.map(item => item.electricity_kwh), 1)
  const maximumOccupancy = Math.max(...rows.map(item => item.occupancy_rate), 0.01)
  couplingChart.setOption({
    color: ['#2563eb', '#d97706'],
    tooltip: {
      trigger: 'axis',
      formatter: params => {
        const index = params[0].dataIndex
        const row = rows[index]
        return `${hourLabel(row.hour)}<br>用电：${row.electricity_kwh} kWh<br>相对占用：${(row.occupancy_rate * 100).toFixed(1)}%`
      }
    },
    legend: { data: ['负荷指数', '占用指数'], top: 2 },
    grid: { left: 58, right: 24, top: 48, bottom: 44 },
    xAxis: { type: 'category', boundaryGap: false, data: rows.map(item => String(item.hour).padStart(2, '0')) },
    yAxis: { type: 'value', min: 0, max: 100, name: '峰值=100', splitLine: { lineStyle: { color: '#e2e8f0' } } },
    series: [
      { name: '负荷指数', type: 'line', smooth: 0.25, symbolSize: 5, data: rows.map(item => Number((item.electricity_kwh / maximumLoad * 100).toFixed(1))) },
      { name: '占用指数', type: 'line', smooth: 0.25, symbolSize: 5, lineStyle: { type: 'dashed', width: 2 }, data: rows.map(item => Number((item.occupancy_rate / maximumOccupancy * 100).toFixed(1))) }
    ]
  }, true)
}

function resizeCharts() {
  heatmapChart?.resize()
  couplingChart?.resize()
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    heatmap.value = await getLoadHeatmap(selectedDate.value)
    selectedDate.value = heatmap.value.date
    await nextTick()
    renderHeatmap()
    renderCouplingChart()
  } catch (err) {
    error.value = err.response?.data?.detail || '负荷热力图加载失败，请确认日期范围和后端数据服务。'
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
  heatmapChart?.dispose()
  couplingChart?.dispose()
})
</script>

<style scoped>
.heatmap-page { max-width: 1680px; margin: 0 auto; }
.page-heading-row, .panel-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }
.page-controls { display: flex; align-items: center; gap: 10px; }
.metric-caption { margin-top: 8px; color: #94a3b8; font-size: 12px; }
.text-metric { font-size: 23px; }
.chart-subtitle { margin-top: -7px; color: #64748b; font-size: 12px; }
.main-heatmap-card { border-top: 3px solid #2563eb; }
.large-heatmap { width: 100%; height: 500px; }
.analysis-grid { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(380px, 0.75fr); gap: 14px; }
.definition-card { border-left: 4px solid #0f766e; }
.definition-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.definition-grid > div { padding: 13px; border-radius: 10px; background: #f8fafc; }
.definition-grid span, .definition-grid strong { display: block; }
.definition-grid span { color: #64748b; font-size: 12px; }
.definition-grid strong { margin-top: 7px; color: #334155; font-size: 13px; line-height: 1.6; }
@media (max-width: 1200px) {
  .analysis-grid { grid-template-columns: 1fr; }
  .definition-grid { grid-template-columns: 1fr; }
}
@media (max-width: 850px) {
  .page-heading-row, .panel-heading { flex-direction: column; }
  .page-controls { align-items: flex-start; flex-direction: column; }
}
</style>
