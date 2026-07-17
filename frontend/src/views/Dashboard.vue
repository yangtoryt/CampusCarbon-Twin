<template>
  <div class="page cockpit-page">
    <section class="cockpit-hero">
      <div class="hero-copy">
        <div class="hero-eyebrow">校园运行画像 · {{ overview.date || '数据加载中' }}</div>
        <h1>校园能碳驾驶舱</h1>
        <p>
          汇总 I-BLEND 公开实测用电、Wi-Fi 相对占用指数、规则异常与策略情景，
          用一张驾驶舱回答“哪里用得多、何时出现异常、可以比较哪些措施”。
        </p>
        <div class="hero-actions">
          <el-button v-if="!caseActive" type="warning" size="large" @click="startCase">开始</el-button>
          <el-button v-else type="primary" size="large" @click="goToAnomalies">查看异常原因</el-button>
          <el-button class="hero-secondary" size="large" @click="$router.push('/heatmap')">查看负荷热力图</el-button>
          <el-button class="hero-secondary" size="large" @click="$router.push('/efficiency')">进入能效对标</el-button>
        </div>
      </div>
      <div class="hero-case">
        <span>固定案例</span>
        <strong>{{ CASE_STUDY.buildingName }}低占用高用电</strong>
        <small>{{ CASE_STUDY.date }} · {{ CASE_STUDY.anomalyCount }} 条可复核异常</small>
        <div class="hero-case-route">异常证据 → 楼栋分析 → 策略比较 → 结果报告</div>
      </div>
    </section>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />
    <el-alert
      v-if="overview.dataset"
      class="source-note"
      type="info"
      :closable="false"
      show-icon
      :title="`${overview.dataset.dataset_name}｜${overview.date_label || '原型数据日'} ${overview.date}`"
      description="用电来自印度 IIIT-D 的 I-BLEND 公开实测数据；碳排按湖南 2022 电力因子作迁移情景换算，不代表 IIIT-D 历史真实碳排，也不是参赛学校现场数据。"
    />

    <div class="cockpit-metrics" v-loading="loading">
      <el-card class="cockpit-metric primary-metric">
        <span>数据日总用电</span>
        <strong>{{ formatNumber(overview.total_electricity_kwh) }}<small>kWh</small></strong>
        <em>7 栋楼智能电表小时数据</em>
      </el-card>
      <el-card class="cockpit-metric">
        <span>情景碳排</span>
        <strong>{{ formatNumber(overview.total_co2_kg) }}<small>kgCO₂</small></strong>
        <em>湖南 2022 电力因子换算</em>
      </el-card>
      <el-card class="cockpit-metric">
        <span>最大负荷</span>
        <strong>{{ formatNumber(overview.peak_power_kw) }}<small>kW</small></strong>
        <em>发生于 {{ overview.peak_time || '-' }}</em>
      </el-card>
      <el-card class="cockpit-metric warning-metric">
        <span>规则异常</span>
        <strong>{{ overview.anomaly_count ?? '-' }}<small>条</small></strong>
        <em>用于筛查，控制前需人工复核</em>
      </el-card>
      <el-card class="cockpit-metric">
        <span>占用—负荷同步性</span>
        <strong>{{ correlationText }}<small>r</small></strong>
        <em>{{ correlationInterpretation }}</em>
      </el-card>
    </div>

    <div class="dashboard-grid">
      <el-card class="chart-card grid-span-8">
        <div class="panel-heading">
          <div>
            <div class="chart-title">校园小时负荷走势</div>
            <div class="chart-subtitle">{{ heatmap.date }} · 7 栋楼小时用电合计 · kWh</div>
          </div>
          <el-tag effect="plain">24 个小时样本</el-tag>
        </div>
        <div ref="loadChartRef" class="chart"></div>
      </el-card>

      <el-card class="chart-card grid-span-4 decision-card">
        <div class="chart-title">运行研判</div>
        <div class="decision-list">
          <div>
            <span>最高碳排楼栋</span>
            <strong>{{ topBuilding?.name || '-' }}</strong>
            <small>{{ formatNumber(topBuilding?.today_co2_kg) }} kgCO₂</small>
          </div>
          <div>
            <span>策略情景潜力</span>
            <strong>{{ formatNumber(overview.estimated_saving_kwh) }} kWh</strong>
            <small>{{ overview.estimate_basis || '参数加载中' }}</small>
          </div>
          <div>
            <span>下一步动作</span>
            <strong>{{ overview.anomaly_count ? '先复核异常，再比较策略' : '继续观察负荷结构' }}</strong>
            <small>不将情景估算表述为实际节能</small>
          </div>
        </div>
        <el-button type="primary" plain @click="$router.push('/scenario')">进入多策略比较</el-button>
      </el-card>

      <el-card class="chart-card grid-span-7">
        <div class="panel-heading">
          <div>
            <div class="chart-title">楼栋 × 小时负荷热力图</div>
            <div class="chart-subtitle">颜色越深表示该小时实测用电越高</div>
          </div>
          <el-button text type="primary" @click="$router.push('/heatmap')">展开分析</el-button>
        </div>
        <div ref="heatmapChartRef" class="chart heatmap-preview"></div>
      </el-card>

      <el-card class="chart-card grid-span-5">
        <div class="panel-heading">
          <div>
            <div class="chart-title">楼栋用电排行</div>
            <div class="chart-subtitle">原型数据日实测用电 · kWh</div>
          </div>
          <el-button text type="primary" @click="$router.push('/efficiency')">查看单位面积对标</el-button>
        </div>
        <div ref="rankChartRef" class="chart"></div>
      </el-card>

      <el-card class="chart-card grid-span-5">
        <div class="chart-title">异常类型分布</div>
        <div class="chart-subtitle">当前数据日规则触发次数，不等同于设备故障</div>
        <div ref="anomalyChartRef" class="small-chart"></div>
      </el-card>

      <el-card class="chart-card grid-span-7 credibility-panel">
        <div class="panel-heading">
          <div>
            <div class="chart-title">数据可信卡</div>
            <div class="chart-subtitle">公开实测数据来源、覆盖与处理边界</div>
          </div>
          <el-tag :type="dataset.quality?.status === 'pass' ? 'success' : 'warning'" effect="dark">
            {{ dataset.quality?.status === 'pass' ? '质量核验通过' : '质量状态待确认' }}
          </el-tag>
        </div>
        <div class="trust-grid">
          <div><span>数据来源</span><strong>I-BLEND / IIIT-D</strong><small>公开实测电力与 Wi-Fi 数据</small></div>
          <div><span>处理规模</span><strong>{{ dataset.quality?.row_counts?.buildings || '-' }} 栋 · {{ dataset.quality?.window?.hours || '-' }} 小时</strong><small>{{ dataset.quality?.row_counts?.energy_hourly || '-' }} 条小时用电记录</small></div>
          <div><span>完整性检查</span><strong>{{ validationIssueCount }} 项问题</strong><small>重复、空值、负值与指数越界</small></div>
          <div><span>原始文件核验</span><strong>{{ dataset.archive_integrity?.verified_count || 0 }} / {{ dataset.archive_integrity?.archive_count || 0 }}</strong><small>文件大小与 MD5 一致</small></div>
        </div>
        <div class="trust-footer">
          <span>公开数据验证 ≠ 本校现场实证；相对占用指数 ≠ 真实人数。</span>
          <div>
            <a :href="dataset.collection_url" target="_blank" rel="noreferrer">数据集来源</a>
            <a :href="dataset.paper_url" target="_blank" rel="noreferrer">配套论文</a>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { getAnomalies, getBuildings, getDataset, getLoadHeatmap, getOverview } from '../api'
import { buildCaseRoute, CASE_STUDY, isCaseStudyActive } from '../config/caseStudy'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const error = ref('')
const overview = ref({})
const buildings = ref([])
const anomalies = ref([])
const dataset = ref({})
const heatmap = ref({ rows: [], campus_hourly: [] })
const loadChartRef = ref(null)
const heatmapChartRef = ref(null)
const rankChartRef = ref(null)
const anomalyChartRef = ref(null)
const charts = new Map()

const caseActive = computed(() => isCaseStudyActive(route))
const topBuilding = computed(() => [...buildings.value]
  .sort((a, b) => b.today_co2_kg - a.today_co2_kg)[0])
const correlationText = computed(() => {
  const value = heatmap.value.occupancy_load_correlation
  return value === null || value === undefined ? 'N/A' : Number(value).toFixed(2)
})
const correlationInterpretation = computed(() => {
  const value = heatmap.value.occupancy_load_correlation
  if (value === null || value === undefined) return '样本变化不足，无法计算'
  const strength = Math.abs(value) >= 0.7 ? '较强' : Math.abs(value) >= 0.4 ? '中等' : '较弱'
  const direction = value >= 0 ? '正向同步' : '反向同步'
  return `${strength}${direction}，仅描述相关性`
})
const validationIssueCount = computed(() => Object.values(dataset.value.quality?.checks || {})
  .reduce((total, value) => total + Number(value || 0), 0))
const anomalyBreakdown = computed(() => {
  const counts = new Map()
  anomalies.value.forEach(item => counts.set(item.anomaly_type_cn, (counts.get(item.anomaly_type_cn) || 0) + 1))
  return [...counts.entries()].map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value)
})

function formatNumber(value) {
  return value === null || value === undefined || value === '' ? '-' : Number(value).toLocaleString('zh-CN', { maximumFractionDigits: 2 })
}

function startCase() {
  router.push(buildCaseRoute('overview'))
}

function goToAnomalies() {
  router.push(buildCaseRoute('anomalies'))
}

function chartFor(key, element) {
  if (!element) return null
  if (!charts.has(key)) charts.set(key, echarts.init(element))
  return charts.get(key)
}

function renderLoadChart() {
  const chart = chartFor('load', loadChartRef.value)
  if (!chart || !heatmap.value.campus_hourly?.length) return
  const rows = heatmap.value.campus_hourly
  chart.setOption({
    color: ['#2563eb'],
    tooltip: { trigger: 'axis', valueFormatter: value => `${value} kWh` },
    grid: { left: 62, right: 24, top: 34, bottom: 42 },
    xAxis: { type: 'category', boundaryGap: false, data: rows.map(item => `${String(item.hour).padStart(2, '0')}:00`) },
    yAxis: { type: 'value', name: 'kWh', min: 0, splitLine: { lineStyle: { color: '#e2e8f0' } } },
    series: [{
      name: '校园小时用电',
      type: 'line',
      smooth: 0.25,
      symbol: 'circle',
      symbolSize: 5,
      lineStyle: { width: 3 },
      areaStyle: { color: 'rgba(37, 99, 235, 0.12)' },
      data: rows.map(item => item.electricity_kwh),
      markPoint: { symbolSize: 46, data: [{ type: 'max', name: '峰值' }] }
    }]
  }, true)
}

function renderHeatmapChart() {
  const chart = chartFor('heatmap', heatmapChartRef.value)
  if (!chart || !heatmap.value.rows?.length) return
  const points = []
  heatmap.value.rows.forEach((row, rowIndex) => row.values.forEach(item => {
    if (item.electricity_kwh !== null) points.push([item.hour, rowIndex, item.electricity_kwh])
  }))
  const maximum = Math.max(...points.map(item => item[2]), 1)
  chart.setOption({
    tooltip: { formatter: params => `${heatmap.value.rows[params.value[1]].name}<br>${String(params.value[0]).padStart(2, '0')}:00<br>${params.value[2]} kWh` },
    grid: { left: 72, right: 70, top: 24, bottom: 48 },
    xAxis: { type: 'category', data: heatmap.value.hours.map(hour => String(hour).padStart(2, '0')), splitArea: { show: true } },
    yAxis: { type: 'category', data: heatmap.value.rows.map(item => item.name), splitArea: { show: true } },
    visualMap: { min: 0, max: maximum, calculable: false, orient: 'vertical', right: 4, top: 'middle', inRange: { color: ['#eff6ff', '#93c5fd', '#2563eb', '#172554'] } },
    series: [{ type: 'heatmap', data: points, emphasis: { itemStyle: { borderColor: '#0f172a', borderWidth: 1 } } }]
  }, true)
}

function renderRankChart() {
  const chart = chartFor('rank', rankChartRef.value)
  if (!chart || buildings.value.length === 0) return
  const sorted = [...buildings.value].sort((a, b) => a.today_electricity_kwh - b.today_electricity_kwh)
  chart.setOption({
    color: ['#2563eb'],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, valueFormatter: value => `${value} kWh` },
    grid: { left: 78, right: 34, top: 18, bottom: 32 },
    xAxis: { type: 'value', min: 0, name: 'kWh', splitLine: { lineStyle: { color: '#e2e8f0' } } },
    yAxis: { type: 'category', data: sorted.map(item => item.name) },
    series: [{ type: 'bar', barWidth: 18, data: sorted.map(item => item.today_electricity_kwh), label: { show: true, position: 'right' }, itemStyle: { borderRadius: [0, 5, 5, 0] } }]
  }, true)
}

function renderAnomalyChart() {
  const chart = chartFor('anomaly', anomalyChartRef.value)
  if (!chart) return
  const data = anomalyBreakdown.value
  if (!data.length) {
    chart.clear()
    chart.setOption({ title: { text: '当前数据日未触发规则异常', left: 'center', top: 'middle', textStyle: { color: '#64748b', fontSize: 14, fontWeight: 500 } } })
    return
  }
  chart.setOption({
    color: ['#d97706'],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 126, right: 32, top: 18, bottom: 32 },
    xAxis: { type: 'value', minInterval: 1, min: 0, splitLine: { lineStyle: { color: '#e2e8f0' } } },
    yAxis: { type: 'category', data: data.map(item => item.name).reverse() },
    series: [{ type: 'bar', barMaxWidth: 22, data: data.map(item => item.value).reverse(), label: { show: true, position: 'right' }, itemStyle: { borderRadius: [0, 5, 5, 0] } }]
  }, true)
}

function renderCharts() {
  renderLoadChart()
  renderHeatmapChart()
  renderRankChart()
  renderAnomalyChart()
}

function resizeCharts() {
  charts.forEach(chart => chart.resize())
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const date = caseActive.value ? CASE_STUDY.date : undefined
    const [overviewResult, buildingResult, anomalyResult, datasetResult, heatmapResult] = await Promise.all([
      getOverview(date),
      getBuildings(date),
      getAnomalies(date ? { date } : {}),
      getDataset(),
      getLoadHeatmap(date)
    ])
    overview.value = overviewResult
    buildings.value = buildingResult
    anomalies.value = anomalyResult
    dataset.value = datasetResult
    heatmap.value = heatmapResult
    await nextTick()
    renderCharts()
  } catch (err) {
    error.value = err.response?.data?.detail || '驾驶舱数据加载失败，请确认后端数据服务已启动。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

watch(() => route.query.case, loadData)
onMounted(() => {
  window.addEventListener('resize', resizeCharts)
  loadData()
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeCharts)
  charts.forEach(chart => chart.dispose())
  charts.clear()
})
</script>

<style scoped>
.cockpit-page { max-width: 1680px; margin: 0 auto; }
.cockpit-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.7fr) minmax(290px, 0.7fr);
  gap: 28px;
  margin-bottom: 14px;
  padding: 26px 28px;
  overflow: hidden;
  border-radius: 16px;
  background: radial-gradient(circle at 88% 18%, rgba(59,130,246,0.34), transparent 30%), linear-gradient(135deg, #0f172a, #172554 62%, #1e3a8a);
  color: #ffffff;
}
.hero-eyebrow { color: #93c5fd; font-size: 12px; font-weight: 800; letter-spacing: 0.14em; }
.hero-copy h1 { margin: 8px 0 10px; font-size: 30px; }
.hero-copy p { max-width: 790px; margin: 0; color: #cbd5e1; line-height: 1.75; }
.hero-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; }
.hero-actions .el-button { margin-left: 0; }
.hero-secondary { border-color: rgba(255,255,255,0.28); background: rgba(255,255,255,0.08); color: #ffffff; }
.hero-case { align-self: stretch; padding: 18px; border: 1px solid rgba(147,197,253,0.24); border-radius: 14px; background: rgba(15,23,42,0.42); }
.hero-case span, .hero-case strong, .hero-case small { display: block; }
.hero-case span { color: #fbbf24; font-size: 12px; font-weight: 800; }
.hero-case strong { margin-top: 14px; font-size: 19px; }
.hero-case small { margin-top: 7px; color: #cbd5e1; }
.hero-case-route { margin-top: 18px; padding-top: 14px; border-top: 1px solid rgba(255,255,255,0.12); color: #93c5fd; font-size: 12px; line-height: 1.65; }
.cockpit-metrics { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; }
.cockpit-metric { border: 1px solid #e2e8f0; border-radius: 12px; }
.cockpit-metric :deep(.el-card__body) { padding: 17px; }
.cockpit-metric span, .cockpit-metric em { display: block; color: #64748b; font-size: 12px; font-style: normal; }
.cockpit-metric strong { display: block; margin: 8px 0 6px; color: #0f172a; font-size: 26px; }
.cockpit-metric strong small { display: inline; margin-left: 5px; color: #64748b; font-size: 12px; }
.primary-metric { border-top: 3px solid #2563eb; }
.warning-metric { border-top: 3px solid #d97706; }
.dashboard-grid { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 14px; }
.grid-span-8 { grid-column: span 8; }
.grid-span-7 { grid-column: span 7; }
.grid-span-5 { grid-column: span 5; }
.grid-span-4 { grid-column: span 4; }
.panel-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }
.chart-subtitle { margin-top: -7px; color: #64748b; font-size: 12px; }
.heatmap-preview { height: 340px; }
.decision-list { display: grid; gap: 12px; margin: 6px 0 18px; }
.decision-list div { padding: 12px 14px; border: 1px solid #e2e8f0; border-radius: 10px; background: #f8fafc; }
.decision-list span, .decision-list strong, .decision-list small { display: block; }
.decision-list span, .decision-list small { color: #64748b; font-size: 12px; }
.decision-list strong { margin: 6px 0 4px; color: #172554; }
.credibility-panel { border-top: 3px solid #0f766e; }
.trust-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.trust-grid > div { padding: 13px; border-radius: 10px; background: #f8fafc; }
.trust-grid span, .trust-grid strong, .trust-grid small { display: block; }
.trust-grid span, .trust-grid small { color: #64748b; font-size: 12px; }
.trust-grid strong { margin: 6px 0 4px; color: #0f172a; }
.trust-footer { display: flex; justify-content: space-between; gap: 14px; margin-top: 14px; padding-top: 13px; border-top: 1px solid #e2e8f0; color: #92400e; font-size: 12px; }
.trust-footer a { margin-left: 14px; color: #2563eb; font-weight: 700; }
@media (max-width: 1280px) {
  .cockpit-metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .grid-span-8, .grid-span-7, .grid-span-5, .grid-span-4 { grid-column: span 12; }
}
@media (max-width: 900px) {
  .cockpit-hero { grid-template-columns: 1fr; }
  .cockpit-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .trust-grid { grid-template-columns: 1fr; }
  .trust-footer { flex-direction: column; }
  .trust-footer a { margin: 0 14px 0 0; }
}
</style>
