<template>
  <div class="page scenario-page">
    <div class="page-title">多策略比较</div>
    <div class="page-subtitle">在同一楼栋、同一时段和同一实测基准下，比较最多 3 项参数化策略的节电、减碳与削峰潜力。</div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />
    <el-alert
      v-if="caseActive"
      class="source-note"
      type="warning"
      :closable="false"
      show-icon
      title="固定案例参数"
      :description="`${CASE_STUDY.buildingName}｜${CASE_STUDY.scenarioName}｜${CASE_STUDY.startTime.slice(11, 16)}—${CASE_STUDY.endTime.slice(11, 16)}。降幅为原型参数，不是现场实测结果。`"
    />

    <el-card class="selection-card">
      <div class="selection-grid">
        <label>
          <span>目标楼栋</span>
          <el-select v-model="selectedBuildingId" :disabled="caseActive" @change="onBuildingChange">
            <el-option
              v-for="item in buildings"
              :key="item.building_id"
              :label="`${item.type_cn} · ${item.name}`"
              :value="item.building_id"
            />
          </el-select>
        </label>
        <label class="strategy-selector">
          <span>比较策略（最多 3 项）</span>
          <el-select
            v-model="selectedScenarioIds"
            multiple
            collapse-tags
            collapse-tags-tooltip
            :multiple-limit="3"
            :disabled="caseActive"
            placeholder="选择策略"
          >
            <el-option
              v-for="item in compatibleScenarios"
              :key="item.scenario_id"
              :label="`${item.target_type === 'all' ? '通用' : selectedBuilding?.type_cn} · ${item.name}`"
              :value="item.scenario_id"
            />
          </el-select>
        </label>
        <label>
          <span>原型数据日</span>
          <el-date-picker
            v-model="selectedDate"
            type="date"
            value-format="YYYY-MM-DD"
            format="YYYY-MM-DD"
            :clearable="false"
            :disabled="caseActive"
          />
        </label>
        <label>
          <span>比较时段</span>
          <div class="time-range">
            <el-time-select v-model="startTime" start="00:00" step="01:00" end="22:00" :disabled="caseActive" />
            <span>至</span>
            <el-time-select v-model="endTime" start="01:00" step="01:00" end="23:00" :disabled="caseActive" />
          </div>
        </label>
        <div class="selection-action">
          <el-button type="primary" size="large" :loading="loading" @click="run">比较策略</el-button>
        </div>
      </div>
      <div class="selection-footnote">
        所有策略共享相同的楼栋、时间范围和实测基准；跨楼栋、跨时段结果不放在同一图中比较。
      </div>
    </el-card>

    <div v-if="results.length" class="card-grid grid-4 comparison-metrics">
      <el-card class="metric-card">
        <div class="metric-label">已比较策略</div>
        <div class="metric-value">{{ results.length }}<span class="metric-unit">项</span></div>
        <div class="metric-caption">同口径情景结果</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">最高节电潜力</div>
        <div class="metric-value">{{ formatNumber(bestResult?.improvement.saving_kwh) }}<span class="metric-unit">kWh</span></div>
        <div class="metric-caption">{{ bestResult?.scenario_name }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">对应情景减碳</div>
        <div class="metric-value">{{ formatNumber(bestResult?.improvement.co2_reduction_kg) }}<span class="metric-unit">kgCO₂</span></div>
        <div class="metric-caption">由同一电力排放因子换算</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">对应情景削峰</div>
        <div class="metric-value">{{ formatNumber(bestResult?.improvement.peak_reduction_kw) }}<span class="metric-unit">kW</span></div>
        <div class="metric-caption">不含启停动态与负荷反弹</div>
      </el-card>
    </div>

    <el-card v-if="results.length" class="chart-card comparison-chart-card">
      <div class="panel-heading">
        <div>
          <div class="chart-title">策略情景结果比较</div>
          <div class="chart-subtitle">{{ periodLabel }} · 同一实测基准</div>
        </div>
        <el-segmented v-model="selectedMetric" :options="metricOptions" @change="renderChart" />
      </div>
      <div ref="chartRef" class="chart"></div>
    </el-card>

    <el-card v-if="results.length" class="chart-card">
      <div class="chart-title">策略对比明细</div>
      <el-table :data="results" border stripe size="small">
        <el-table-column prop="scenario_name" label="策略" min-width="220" fixed />
        <el-table-column label="假设降幅" width="100">
          <template #default="{ row }">{{ (row.improvement.peak_reduction_rate * 100).toFixed(1) }}%</template>
        </el-table-column>
        <el-table-column prop="improvement.saving_kwh" label="潜在节电 kWh" width="125" sortable />
        <el-table-column prop="improvement.co2_reduction_kg" label="情景减碳 kgCO₂" width="145" sortable />
        <el-table-column prop="improvement.peak_reduction_kw" label="情景削峰 kW" width="125" sortable />
        <el-table-column prop="improvement.comfort_impact" label="舒适度影响" width="110" />
        <el-table-column prop="improvement.risk_level" label="风险" width="80" />
        <el-table-column prop="applicability" label="适用边界" min-width="260" />
      </el-table>
    </el-card>

    <el-card v-if="results.length" class="chart-card evidence-card">
      <div class="evidence-title-row">
        <div>
          <div class="chart-title">证据与计算口径</div>
          <div class="chart-subtitle">三层证据分开表达，避免把参数估算写成实际节能</div>
        </div>
        <el-tag type="warning" effect="dark">参数化情景估算</el-tag>
      </div>
      <div class="formula-box">
        策略后用电 = 同一目标时段实测用电 ×（1 − 各策略假设降幅 {{ reductionRates }}）
      </div>
      <div class="evidence-grid">
        <div class="evidence-item strong-evidence">
          <span>实测历史数据</span><strong>强证据</strong><small>I-BLEND 智能电表小时用电</small>
        </div>
        <div class="evidence-item rule-evidence">
          <span>预测与异常</span><strong>模型 / 规则结果</strong><small>历史留出回测与可解释阈值</small>
        </div>
        <div class="evidence-item scenario-evidence">
          <span>节电与减碳</span><strong>情景参数估算</strong><small>策略降幅未经过现场控制实验验证</small>
        </div>
      </div>
      <div class="comparison-warning">
        “最高节电潜力”只表示当前假设降幅下的数值最大，不自动等同于最优方案；实际选择还需综合舒适度、设备安全和实施成本。
      </div>
    </el-card>

    <div v-if="caseActive && results.length" class="case-report-action">
      <div>
        <strong>情景计算完成</strong>
        <span>报告将同时保留实测基准、假设降幅和情景结果，避免把估算写成实际节能。</span>
      </div>
      <el-button type="primary" size="large" @click="goToReport">生成案例报告</el-button>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { compareScenarios, getBuildings, getScenarios } from '../api'
import { buildCaseRoute, CASE_STUDY, isCaseStudyActive } from '../config/caseStudy'

const route = useRoute()
const router = useRouter()
const buildings = ref([])
const scenarios = ref([])
const selectedBuildingId = ref('B005')
const selectedScenarioIds = ref(['S003', 'S007', 'S008'])
const selectedDate = ref(CASE_STUDY.date)
const startTime = ref('03:00')
const endTime = ref('10:00')
const selectedMetric = ref('saving_kwh')
const results = ref([])
const loading = ref(false)
const error = ref('')
const chartRef = ref(null)
let chart = null

const metricOptions = [
  { label: '潜在节电', value: 'saving_kwh' },
  { label: '情景减碳', value: 'co2_reduction_kg' },
  { label: '情景削峰', value: 'peak_reduction_kw' }
]
const metricDefinitions = {
  saving_kwh: { label: '潜在节电', unit: 'kWh' },
  co2_reduction_kg: { label: '情景减碳', unit: 'kgCO₂' },
  peak_reduction_kw: { label: '情景削峰', unit: 'kW' }
}
const caseActive = computed(() => isCaseStudyActive(route))
const selectedBuilding = computed(() => buildings.value.find(item => item.building_id === selectedBuildingId.value))
const compatibleScenarios = computed(() => {
  if (!selectedBuilding.value) return []
  return scenarios.value.filter(item => item.target_type === selectedBuilding.value.type || item.target_type === 'all')
})
const bestResult = computed(() => [...results.value].sort((a, b) => b.improvement.saving_kwh - a.improvement.saving_kwh)[0])
const periodLabel = computed(() => results.value[0]
  ? `${results.value[0].period.start_time.slice(0, 16)}—${results.value[0].period.end_time.slice(11, 16)}`
  : '-')
const reductionRates = computed(() => results.value.map(item => `${(item.improvement.peak_reduction_rate * 100).toFixed(0)}%`).join('、'))

function formatNumber(value) {
  return value === null || value === undefined ? '-' : Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 2 })
}

function onBuildingChange() {
  selectedScenarioIds.value = compatibleScenarios.value.slice(0, 3).map(item => item.scenario_id)
  results.value = []
}

function buildTimestamp(date, time) {
  return `${date}T${time}:00`
}

function renderChart() {
  if (!chartRef.value || !results.value.length) return
  if (!chart) chart = echarts.init(chartRef.value)
  const definition = metricDefinitions[selectedMetric.value]
  const rows = [...results.value].sort((a, b) => a.improvement[selectedMetric.value] - b.improvement[selectedMetric.value])
  chart.setOption({
    color: ['#2563eb'],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, valueFormatter: value => `${value} ${definition.unit}` },
    grid: { left: 260, right: 54, top: 28, bottom: 44 },
    xAxis: { type: 'value', min: 0, name: definition.unit, splitLine: { lineStyle: { color: '#e2e8f0' } } },
    yAxis: { type: 'category', data: rows.map(item => item.scenario_name) },
    series: [{
      name: definition.label,
      type: 'bar',
      barMaxWidth: 30,
      data: rows.map(item => item.improvement[selectedMetric.value]),
      label: { show: true, position: 'right', formatter: params => `${params.value} ${definition.unit}` },
      itemStyle: { borderRadius: [0, 6, 6, 0] }
    }]
  }, true)
}

function goToReport() {
  router.push(buildCaseRoute('report'))
}

async function run() {
  if (!selectedBuildingId.value || !selectedScenarioIds.value.length) {
    error.value = '请至少选择 1 项策略。'
    return
  }
  const start = caseActive.value ? CASE_STUDY.startTime : buildTimestamp(selectedDate.value, startTime.value)
  const end = caseActive.value ? CASE_STUDY.endTime : buildTimestamp(selectedDate.value, endTime.value)
  if (new Date(start).getTime() >= new Date(end).getTime()) {
    error.value = '比较时段的结束时间必须晚于开始时间。'
    return
  }
  loading.value = true
  error.value = ''
  try {
    const payloads = selectedScenarioIds.value.map(scenarioId => ({
      building_id: selectedBuildingId.value,
      scenario_id: scenarioId,
      start_time: start,
      end_time: end,
      params: {}
    }))
    results.value = await compareScenarios(payloads)
    await nextTick()
    renderChart()
  } catch (err) {
    error.value = err.response?.data?.detail || err.message || '策略比较失败，请检查楼栋、策略与时间范围。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

async function init() {
  error.value = ''
  try {
    const [buildingResult, scenarioResult] = await Promise.all([getBuildings(), getScenarios()])
    buildings.value = buildingResult
    scenarios.value = scenarioResult
    if (caseActive.value) {
      selectedBuildingId.value = CASE_STUDY.buildingId
      selectedScenarioIds.value = [CASE_STUDY.scenarioId]
      selectedDate.value = CASE_STUDY.date
      startTime.value = CASE_STUDY.startTime.slice(11, 16)
      endTime.value = CASE_STUDY.endTime.slice(11, 16)
    } else {
      selectedBuildingId.value = 'B005'
      selectedScenarioIds.value = ['S003', 'S007', 'S008']
      selectedDate.value = CASE_STUDY.date
      startTime.value = '03:00'
      endTime.value = '10:00'
    }
    results.value = []
    await run()
  } catch (err) {
    error.value = err.response?.data?.detail || '策略数据加载失败，请确认数据服务已启动。'
    console.error(err)
  }
}

function resizeChart() {
  chart?.resize()
}

watch(() => route.query.case, init)
onMounted(() => {
  window.addEventListener('resize', resizeChart)
  init()
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  chart?.dispose()
})
</script>

<style scoped>
.scenario-page { max-width: 1680px; margin: 0 auto; }
.selection-card { border-top: 3px solid #2563eb; }
.selection-grid { display: grid; grid-template-columns: minmax(180px, 0.8fr) minmax(300px, 1.5fr) minmax(170px, 0.8fr) minmax(260px, 1fr) auto; align-items: end; gap: 12px; }
.selection-grid label > span { display: block; margin-bottom: 7px; color: #64748b; font-size: 12px; font-weight: 700; }
.selection-grid .el-select, .selection-grid .el-date-editor { width: 100%; }
.time-range { display: flex; align-items: center; gap: 8px; }
.time-range .el-select { min-width: 105px; }
.selection-footnote { margin-top: 13px; padding-top: 12px; border-top: 1px solid #e2e8f0; color: #64748b; font-size: 12px; }
.comparison-metrics { margin-top: 14px; }
.metric-caption { min-height: 32px; margin-top: 8px; color: #94a3b8; font-size: 12px; line-height: 1.45; }
.panel-heading, .evidence-title-row, .case-report-action { display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; }
.chart-subtitle { margin-top: -7px; color: #64748b; font-size: 12px; }
.comparison-chart-card { border-top: 3px solid #2563eb; }
.formula-box { margin-bottom: 14px; padding: 14px 16px; border: 1px solid #bfdbfe; border-radius: 10px; background: #eff6ff; color: #1e3a8a; font-size: 15px; font-weight: 700; text-align: center; }
.evidence-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.evidence-item { padding: 14px; border: 1px solid #e2e8f0; border-radius: 10px; background: #f8fafc; }
.evidence-item span, .evidence-item strong, .evidence-item small { display: block; }
.evidence-item span, .evidence-item small { color: #64748b; font-size: 12px; }
.evidence-item strong { margin: 7px 0 5px; font-size: 17px; }
.strong-evidence strong { color: #15803d; }
.rule-evidence strong { color: #1d4ed8; }
.scenario-evidence strong { color: #b45309; }
.comparison-warning { margin-top: 14px; padding: 12px 14px; border-left: 4px solid #d97706; border-radius: 8px; background: #fffbeb; color: #92400e; line-height: 1.65; }
.case-report-action { align-items: center; margin-top: 14px; padding: 16px 18px; border: 1px solid #bfdbfe; border-radius: 12px; background: #eff6ff; }
.case-report-action strong, .case-report-action span { display: block; }
.case-report-action strong { color: #1e3a8a; }
.case-report-action span { margin-top: 5px; color: #475569; }
@media (max-width: 1400px) {
  .selection-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .selection-action { grid-column: span 2; }
}
@media (max-width: 900px) {
  .selection-grid, .evidence-grid { grid-template-columns: 1fr; }
  .selection-action { grid-column: span 1; }
  .panel-heading, .evidence-title-row, .case-report-action { flex-direction: column; }
}
</style>
