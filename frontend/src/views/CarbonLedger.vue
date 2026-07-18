<template>
  <div class="page ledger-page">
    <div class="page-heading-row">
      <div>
        <div class="page-title">碳排放台账</div>
        <div class="page-subtitle">将小时级公开实测用电、官方电力因子和逐级汇总结果保留在同一条可追溯计算链中。</div>
      </div>
      <div class="ledger-filter">
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          value-format="YYYY-MM-DD"
          format="YYYY-MM-DD"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          :clearable="false"
        />
        <el-button type="primary" :loading="loading" @click="loadLedger">更新台账</el-button>
      </div>
    </div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />
    <el-alert
      class="source-note"
      type="warning"
      :closable="false"
      show-icon
      title="当前为范围2外购电力迁移情景台账，不是参赛学校正式组织碳盘查"
      :description="ledger.boundary?.result_status || '活动数据与排放因子加载中'"
    />

    <div class="card-grid grid-4" v-loading="loading">
      <el-card class="metric-card ledger-primary">
        <div class="metric-label">窗口情景碳排</div>
        <div class="metric-value">{{ formatNumber(ledger.summary?.co2_ton, 3) }}<span class="metric-unit">tCO₂</span></div>
        <div class="metric-caption">{{ ledger.window?.start }}—{{ ledger.window?.end }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">外购电力活动数据</div>
        <div class="metric-value">{{ formatNumber(ledger.summary?.electricity_kwh) }}<span class="metric-unit">kWh</span></div>
        <div class="metric-caption">I-BLEND 小时级公开实测</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">当前排放因子</div>
        <div class="metric-value">{{ formatNumber(ledger.factor?.factor_kg_per_kwh, 4) }}<span class="metric-unit">kgCO₂/kWh</span></div>
        <div class="metric-caption">{{ ledger.factor?.region }} · {{ ledger.factor?.year }} 年</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">活动数据完整度</div>
        <div class="metric-value">{{ percent(ledger.summary?.average_energy_coverage_rate) }}<span class="metric-unit">%</span></div>
        <div class="metric-caption">{{ ledger.summary?.hourly_rows || '-' }} 条楼栋小时记录</div>
      </el-card>
    </div>

    <div class="ledger-grid">
      <el-card class="chart-card trend-card">
        <div class="panel-heading">
          <div>
            <div class="chart-title">逐日用电与情景碳排</div>
            <div class="chart-subtitle">同一活动数据的双轴展示，用于识别日际变化而非多年趋势</div>
          </div>
          <el-tag effect="plain">{{ ledger.window?.days || '-' }} 个数据日</el-tag>
        </div>
        <div ref="trendChartRef" class="chart"></div>
      </el-card>

      <el-card class="chart-card composition-card">
        <div class="chart-title">楼栋碳排构成</div>
        <div class="chart-subtitle">所选窗口内各楼栋范围2迁移情景占比</div>
        <div ref="buildingChartRef" class="chart"></div>
      </el-card>
    </div>

    <el-card class="chart-card evidence-card">
      <div class="panel-heading">
        <div>
          <div class="chart-title">计算链与审计边界</div>
          <div class="chart-subtitle">每个结果都能回到活动数据、排放因子和计算公式</div>
        </div>
        <el-button text type="primary" @click="$router.push('/emission-factors')">查看因子证据</el-button>
      </div>
      <div class="calculation-flow">
        <div><span>01 活动数据</span><strong>{{ ledger.calculation?.activity_evidence }}</strong><small>证据等级：公开实测</small></div>
        <div class="flow-arrow">×</div>
        <div><span>02 排放因子</span><strong>{{ ledger.calculation?.factor_evidence }}</strong><small>证据等级：官方发布</small></div>
        <div class="flow-arrow">=</div>
        <div><span>03 情景结果</span><strong>{{ formatNumber(ledger.summary?.co2_kg) }} kgCO₂</strong><small>证据等级：迁移情景计算</small></div>
      </div>
      <div class="boundary-row">
        <div><span>已纳入</span><strong>{{ ledger.boundary?.included }}</strong></div>
        <div><span>暂未纳入</span><strong>{{ (ledger.boundary?.excluded || []).join('；') }}</strong></div>
        <div><span>质量门槛</span><strong>{{ ledger.calculation?.quality_gate }}</strong></div>
      </div>
    </el-card>

    <el-card class="chart-card ledger-table-card">
      <div class="panel-heading">
        <div>
          <div class="chart-title">日—楼栋核算明细</div>
          <div class="chart-subtitle">日用电 × 0.4900 kgCO₂/kWh；表内合计与顶部台账总量一致</div>
        </div>
        <el-select v-model="selectedBuilding" clearable placeholder="全部楼栋" style="width: 180px">
          <el-option v-for="item in ledger.buildings || []" :key="item.building_id" :label="item.name" :value="item.building_id" />
        </el-select>
      </div>
      <el-table :data="filteredEntries" border stripe size="small" max-height="460">
        <el-table-column prop="date" label="数据日" width="110" fixed />
        <el-table-column prop="building_id" label="编号" width="78" />
        <el-table-column prop="name" label="楼栋" width="100" />
        <el-table-column prop="type_cn" label="类型" width="90" />
        <el-table-column prop="electricity_kwh" label="活动数据 kWh" min-width="135" sortable />
        <el-table-column prop="co2_kg" label="情景碳排 kgCO₂" min-width="150" sortable />
        <el-table-column prop="hourly_rows" label="小时记录" width="95" />
        <el-table-column label="原始覆盖率" width="110">
          <template #default="{ row }">{{ percent(row.energy_coverage_rate) }}%</template>
        </el-table-column>
        <el-table-column label="核算状态" width="110">
          <template #default><el-tag type="success" effect="plain">已计算</el-tag></template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { getCarbonLedger } from '../api'

const ledger = ref({ daily: [], buildings: [], entries: [] })
const dateRange = ref([])
const selectedBuilding = ref('')
const loading = ref(false)
const error = ref('')
const trendChartRef = ref(null)
const buildingChartRef = ref(null)
let trendChart
let buildingChart

const filteredEntries = computed(() => selectedBuilding.value
  ? (ledger.value.entries || []).filter(item => item.building_id === selectedBuilding.value)
  : (ledger.value.entries || []))

function formatNumber(value, digits = 2) {
  return value === null || value === undefined
    ? '-'
    : Number(value).toLocaleString('zh-CN', { maximumFractionDigits: digits })
}

function percent(value, digits = 2) {
  return value === null || value === undefined ? '-' : (Number(value) * 100).toFixed(digits)
}

function renderCharts() {
  const daily = ledger.value.daily || []
  const buildings = ledger.value.buildings || []
  if (trendChartRef.value && daily.length) {
    trendChart ||= echarts.init(trendChartRef.value)
    trendChart.setOption({
      color: ['#2563eb', '#0f766e'],
      tooltip: { trigger: 'axis' },
      legend: { top: 0, data: ['用电量', '情景碳排'] },
      grid: { left: 58, right: 58, top: 48, bottom: 42 },
      xAxis: { type: 'category', data: daily.map(item => item.date.slice(5)), axisLabel: { rotate: 35 } },
      yAxis: [
        { type: 'value', name: 'kWh', splitLine: { lineStyle: { color: '#eef2f7' } } },
        { type: 'value', name: 'kgCO₂', splitLine: { show: false } }
      ],
      series: [
        { name: '用电量', type: 'bar', data: daily.map(item => item.electricity_kwh), barMaxWidth: 22 },
        { name: '情景碳排', type: 'line', yAxisIndex: 1, smooth: true, symbolSize: 7, data: daily.map(item => item.co2_kg) }
      ]
    }, true)
  }
  if (buildingChartRef.value && buildings.length) {
    buildingChart ||= echarts.init(buildingChartRef.value)
    buildingChart.setOption({
      color: ['#2563eb', '#0f766e', '#f59e0b', '#7c3aed', '#0891b2', '#64748b', '#dc2626'],
      tooltip: { trigger: 'item', formatter: '{b}<br/>{c} kgCO₂ · {d}%' },
      legend: { type: 'scroll', bottom: 0 },
      series: [{
        type: 'pie',
        radius: ['42%', '68%'],
        center: ['50%', '44%'],
        label: { formatter: '{b}\n{d}%' },
        data: buildings.map(item => ({ name: item.name, value: item.co2_kg }))
      }]
    }, true)
  }
}

async function loadLedger() {
  loading.value = true
  error.value = ''
  try {
    const params = dateRange.value?.length === 2
      ? { start_date: dateRange.value[0], end_date: dateRange.value[1] }
      : {}
    ledger.value = await getCarbonLedger(params)
    dateRange.value = [ledger.value.window.start, ledger.value.window.end]
    await nextTick()
    renderCharts()
  } catch (err) {
    error.value = err.response?.data?.detail || err.message || '碳排放台账加载失败'
  } finally {
    loading.value = false
  }
}

function resizeCharts() {
  trendChart?.resize()
  buildingChart?.resize()
}

onMounted(() => {
  loadLedger()
  window.addEventListener('resize', resizeCharts)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeCharts)
  trendChart?.dispose()
  buildingChart?.dispose()
})
</script>

<style scoped>
.page-heading-row, .panel-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; }
.ledger-filter { display: flex; gap: 10px; align-items: center; }
.metric-caption, .chart-subtitle { margin-top: 7px; color: #94a3b8; font-size: 12px; }
.ledger-primary { border-top: 3px solid #0f766e; }
.ledger-grid { display: grid; grid-template-columns: minmax(0, 1.7fr) minmax(340px, 1fr); gap: 14px; }
.calculation-flow { display: grid; grid-template-columns: 1fr 40px 1fr 40px 1fr; gap: 10px; align-items: stretch; }
.calculation-flow > div:not(.flow-arrow) { padding: 16px; border: 1px solid #dbe5ef; border-radius: 10px; background: #f8fafc; }
.calculation-flow span, .calculation-flow strong, .calculation-flow small { display: block; }
.calculation-flow span { color: #2563eb; font-size: 12px; font-weight: 800; }
.calculation-flow strong { min-height: 44px; margin: 8px 0; color: #0f172a; line-height: 1.45; }
.calculation-flow small { color: #64748b; }
.flow-arrow { display: flex; align-items: center; justify-content: center; color: #64748b; font-size: 24px; font-weight: 800; }
.boundary-row { display: grid; grid-template-columns: 1fr 1.6fr 1.4fr; gap: 10px; margin-top: 12px; }
.boundary-row > div { padding: 12px 14px; border-radius: 8px; background: #eff6ff; }
.boundary-row span, .boundary-row strong { display: block; }
.boundary-row span { color: #64748b; font-size: 12px; }
.boundary-row strong { margin-top: 6px; color: #1e3a8a; font-size: 13px; line-height: 1.5; }
.ledger-table-card :deep(.el-card__body) { padding-bottom: 18px; }
@media (max-width: 1100px) {
  .page-heading-row { flex-direction: column; }
  .ledger-grid { grid-template-columns: 1fr; }
  .calculation-flow { grid-template-columns: 1fr; }
  .flow-arrow { height: 24px; }
  .boundary-row { grid-template-columns: 1fr; }
}
</style>
