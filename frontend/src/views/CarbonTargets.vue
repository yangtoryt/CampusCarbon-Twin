<template>
  <div class="page target-page">
    <div class="page-heading-row">
      <div>
        <div class="page-title">碳目标情景</div>
        <div class="page-subtitle">以公开数据窗口归一化为指数 100，组合能效、清洁电力和运行管理杠杆，检查目标缺口。</div>
      </div>
      <el-tag type="warning" effect="dark" size="large">规划沙盘 · 非统计预测</el-tag>
    </div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />
    <el-alert
      class="source-note"
      type="warning"
      :closable="false"
      show-icon
      title="目标路径是参数化规划情景，不代表学校已经承诺或实现相应减排"
      description="基准由 I-BLEND 公开数据窗口换算并归一化；多年路径采用线性插值，三个杠杆均为可调假设。"
    />

    <el-card class="control-card">
      <div class="control-grid">
        <label>
          <span>规划起点</span>
          <el-input-number v-model="form.planning_start_year" :min="2020" :max="2059" controls-position="right" />
        </label>
        <label>
          <span>目标年份</span>
          <el-input-number v-model="form.target_year" :min="form.planning_start_year + 1" :max="2060" controls-position="right" />
        </label>
        <label class="target-rate-control">
          <span>目标降幅 <strong>{{ form.target_reduction_pct }}%</strong></span>
          <el-slider v-model="form.target_reduction_pct" :min="5" :max="90" :step="1" show-stops />
        </label>
        <div class="control-action">
          <el-button type="primary" size="large" :loading="loading" @click="runTarget">测算目标</el-button>
        </div>
      </div>
      <div class="lever-controls">
        <label>
          <span>设备与系统能效 <strong>{{ form.efficiency_pct }}%</strong></span>
          <el-slider v-model="form.efficiency_pct" :min="0" :max="50" :step="1" />
          <small>设备更新、控制优化与围护结构等综合假设</small>
        </label>
        <label>
          <span>清洁电力替代 <strong>{{ form.clean_energy_pct }}%</strong></span>
          <el-slider v-model="form.clean_energy_pct" :min="0" :max="80" :step="1" />
          <small>绿电、光伏等对剩余电力情景排放的替代比例</small>
        </label>
        <label>
          <span>运行管理优化 <strong>{{ form.management_pct }}%</strong></span>
          <el-slider v-model="form.management_pct" :min="0" :max="30" :step="1" />
          <small>排程、待机与行为管理对剩余排放的改善假设</small>
        </label>
      </div>
    </el-card>

    <div v-if="result.scenario" class="card-grid grid-4 result-metrics" v-loading="loading">
      <el-card class="metric-card">
        <div class="metric-label">归一化规划基准</div>
        <div class="metric-value">100<span class="metric-unit">指数</span></div>
        <div class="metric-caption">{{ result.baseline?.window_start }}—{{ result.baseline?.window_end }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">目标年排放指数</div>
        <div class="metric-value">{{ targetIndex }}<span class="metric-unit">指数</span></div>
        <div class="metric-caption">目标下降 {{ percent(result.target?.reduction_rate) }}%</div>
      </el-card>
      <el-card class="metric-card scenario-card">
        <div class="metric-label">组合情景排放指数</div>
        <div class="metric-value">{{ scenarioIndex }}<span class="metric-unit">指数</span></div>
        <div class="metric-caption">顺序叠加后下降 {{ percent(result.scenario?.reduction_rate) }}%</div>
      </el-card>
      <el-card class="metric-card" :class="result.scenario?.status === '达到目标' ? 'success-card' : 'gap-card'">
        <div class="metric-label">目标判断</div>
        <div class="metric-value text-value">{{ result.scenario?.status }}</div>
        <div class="metric-caption">{{ result.scenario?.gap_kg ? `仍差 ${formatNumber(result.scenario.gap_kg)} kgCO₂` : '当前参数组合覆盖目标缺口' }}</div>
      </el-card>
    </div>

    <div v-if="result.scenario" class="target-grid">
      <el-card class="chart-card path-card">
        <div class="panel-heading">
          <div>
            <div class="chart-title">目标路径与组合情景</div>
            <div class="chart-subtitle">起点指数 100；线性路径只表达规划节奏，不是未来排放预测</div>
          </div>
          <el-tag :type="result.scenario.status === '达到目标' ? 'success' : 'danger'" effect="plain">{{ result.scenario.status }}</el-tag>
        </div>
        <div ref="pathChartRef" class="chart"></div>
      </el-card>
      <el-card class="chart-card lever-card">
        <div class="chart-title">减排杠杆贡献</div>
        <div class="chart-subtitle">依次作用于剩余排放，贡献量不会重复计算</div>
        <div ref="leverChartRef" class="chart"></div>
      </el-card>
    </div>

    <el-card v-if="result.scenario" class="chart-card budget-card">
      <div class="chart-title">目标预算与情景缺口</div>
      <div class="budget-grid">
        <div><span>基准窗口情景碳排</span><strong>{{ formatNumber(result.baseline?.co2_kg) }} kgCO₂</strong><small>只用于归一化计算</small></div>
        <div><span>目标年允许预算</span><strong>{{ formatNumber(result.target?.budget_kg) }} kgCO₂</strong><small>基准 ×（1 − 目标降幅）</small></div>
        <div><span>组合情景结果</span><strong>{{ formatNumber(result.scenario?.emissions_kg) }} kgCO₂</strong><small>三个杠杆顺序作用</small></div>
        <div><span>目标缺口</span><strong :class="result.scenario?.gap_kg ? 'danger-text' : 'success-text'">{{ formatNumber(result.scenario?.gap_kg) }} kgCO₂</strong><small>大于 0 表示参数组合仍不足</small></div>
      </div>
    </el-card>

    <el-card v-if="result.path?.length" class="chart-card path-table-card">
      <div class="chart-title">年度路径明细</div>
      <el-table :data="result.path" border stripe size="small">
        <el-table-column prop="year" label="规划年份" width="110" />
        <el-table-column prop="target_index" label="目标路径指数" min-width="130" />
        <el-table-column prop="scenario_index" label="组合情景指数" min-width="130" />
        <el-table-column prop="target_budget_kg" label="目标预算 kgCO₂" min-width="150" />
        <el-table-column prop="scenario_emissions_kg" label="组合情景 kgCO₂" min-width="150" />
        <el-table-column label="路径判断" width="110">
          <template #default="{ row }">
            <el-tag :type="row.scenario_index <= row.target_index ? 'success' : 'danger'" effect="plain">
              {{ row.scenario_index <= row.target_index ? '满足' : '有缺口' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card v-if="result.methodology" class="chart-card methodology-card">
      <div class="chart-title">计算假设与风险边界</div>
      <div class="method-grid">
        <div><span>组合方法</span><strong>{{ result.methodology.combination }}</strong></div>
        <div><span>路径方法</span><strong>{{ result.methodology.path }}</strong></div>
        <div><span>核算边界</span><strong>{{ result.methodology.boundary }}</strong></div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import * as echarts from 'echarts'
import { runCarbonTarget } from '../api'

const form = reactive({
  planning_start_year: 2026,
  target_year: 2030,
  target_reduction_pct: 30,
  efficiency_pct: 12,
  clean_energy_pct: 15,
  management_pct: 6
})
const result = ref({ path: [], levers: [] })
const loading = ref(false)
const error = ref('')
const pathChartRef = ref(null)
const leverChartRef = ref(null)
let pathChart
let leverChart

const targetIndex = computed(() => result.value.target ? (100 * (1 - result.value.target.reduction_rate)).toFixed(1) : '-')
const scenarioIndex = computed(() => result.value.scenario ? (100 * (1 - result.value.scenario.reduction_rate)).toFixed(1) : '-')

function formatNumber(value, digits = 2) {
  return value === null || value === undefined
    ? '-'
    : Number(value).toLocaleString('zh-CN', { maximumFractionDigits: digits })
}

function percent(value) {
  return value === null || value === undefined ? '-' : (Number(value) * 100).toFixed(1)
}

function renderCharts() {
  const path = result.value.path || []
  if (pathChartRef.value && path.length) {
    pathChart ||= echarts.init(pathChartRef.value)
    pathChart.setOption({
      color: ['#2563eb', '#f59e0b'],
      tooltip: { trigger: 'axis', valueFormatter: value => `${value} 指数` },
      legend: { top: 0, data: ['目标路径', '组合情景'] },
      grid: { left: 48, right: 24, top: 48, bottom: 36 },
      xAxis: { type: 'category', data: path.map(item => item.year) },
      yAxis: { type: 'value', name: '指数', min: Math.max(0, Math.floor(Math.min(...path.map(item => Math.min(item.target_index, item.scenario_index))) / 10) * 10 - 5), max: 105, splitLine: { lineStyle: { color: '#eef2f7' } } },
      series: [
        { name: '目标路径', type: 'line', data: path.map(item => item.target_index), symbolSize: 8, lineStyle: { width: 3 } },
        { name: '组合情景', type: 'line', data: path.map(item => item.scenario_index), symbolSize: 8, lineStyle: { width: 3, type: 'dashed' } }
      ]
    }, true)
  }
  const levers = result.value.levers || []
  if (leverChartRef.value && levers.length) {
    leverChart ||= echarts.init(leverChartRef.value)
    leverChart.setOption({
      color: ['#0f766e'],
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, valueFormatter: value => `${value} kgCO₂` },
      grid: { left: 110, right: 30, top: 20, bottom: 32 },
      xAxis: { type: 'value', splitLine: { lineStyle: { color: '#eef2f7' } } },
      yAxis: { type: 'category', inverse: true, data: levers.map(item => item.name) },
      series: [{ type: 'bar', data: levers.map(item => item.reduction_kg), barMaxWidth: 28, label: { show: true, position: 'right', formatter: '{c}' } }]
    }, true)
  }
}

async function runTarget() {
  if (form.target_year <= form.planning_start_year) {
    error.value = '目标年份必须晚于规划起点'
    return
  }
  loading.value = true
  error.value = ''
  try {
    result.value = await runCarbonTarget({
      planning_start_year: form.planning_start_year,
      target_year: form.target_year,
      target_reduction_rate: form.target_reduction_pct / 100,
      efficiency_rate: form.efficiency_pct / 100,
      clean_energy_rate: form.clean_energy_pct / 100,
      management_rate: form.management_pct / 100
    })
    await nextTick()
    renderCharts()
  } catch (err) {
    error.value = err.response?.data?.detail || err.message || '碳目标情景测算失败'
  } finally {
    loading.value = false
  }
}

function resizeCharts() {
  pathChart?.resize()
  leverChart?.resize()
}

onMounted(() => {
  runTarget()
  window.addEventListener('resize', resizeCharts)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeCharts)
  pathChart?.dispose()
  leverChart?.dispose()
})
</script>

<style scoped>
.page-heading-row, .panel-heading { display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; }
.control-card { border: 1px solid #dbe5ef; border-radius: 12px; }
.control-grid { display: grid; grid-template-columns: 150px 150px minmax(280px, 1fr) 130px; gap: 18px; align-items: end; }
.control-grid label > span, .lever-controls label > span { display: block; margin-bottom: 9px; color: #475569; font-size: 13px; font-weight: 700; }
.control-grid label strong, .lever-controls label strong { float: right; color: #2563eb; }
.control-action { display: flex; justify-content: flex-end; }
.lever-controls { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 24px; margin-top: 22px; padding-top: 18px; border-top: 1px solid #e2e8f0; }
.lever-controls small { display: block; color: #94a3b8; font-size: 12px; line-height: 1.5; }
.result-metrics { margin-top: 14px; }
.metric-caption, .chart-subtitle { margin-top: 7px; color: #94a3b8; font-size: 12px; }
.scenario-card { border-top: 3px solid #f59e0b; }
.success-card { border-top: 3px solid #059669; }
.gap-card { border-top: 3px solid #dc2626; }
.text-value { font-size: 23px; }
.target-grid { display: grid; grid-template-columns: minmax(0, 1.65fr) minmax(340px, 1fr); gap: 14px; }
.budget-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.budget-grid > div { padding: 14px; border-radius: 9px; background: #f8fafc; border: 1px solid #e2e8f0; }
.budget-grid span, .budget-grid strong, .budget-grid small { display: block; }
.budget-grid span { color: #64748b; font-size: 12px; }
.budget-grid strong { margin: 8px 0; color: #172554; font-size: 19px; }
.budget-grid small { color: #94a3b8; font-size: 12px; line-height: 1.5; }
.danger-text { color: #dc2626 !important; }
.success-text { color: #059669 !important; }
.method-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.method-grid > div { padding: 13px 14px; border-radius: 8px; background: #f8fafc; border: 1px solid #e2e8f0; }
.method-grid span, .method-grid strong { display: block; }
.method-grid span { color: #2563eb; font-size: 12px; font-weight: 800; }
.method-grid strong { margin-top: 7px; color: #475569; font-size: 13px; line-height: 1.6; }
@media (max-width: 1150px) {
  .control-grid { grid-template-columns: 1fr 1fr; }
  .lever-controls, .target-grid, .method-grid { grid-template-columns: 1fr; }
  .budget-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
