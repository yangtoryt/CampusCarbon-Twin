<template>
  <div class="page">
    <div class="page-title">楼栋详情</div>
    <div class="page-subtitle">展示单栋楼在原型数据日的实测用电、相对占用指数与情景碳排。</div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />

    <el-alert
      v-if="caseActive"
      class="source-note"
      title="案例楼栋分析"
      description="当前锁定餐饮楼与 2017-10-12 数据日；曲线标注 04:00 和 09:00 两个异常证据点。"
      type="warning"
      :closable="false"
      show-icon
    />

    <div class="toolbar">
      <el-select v-model="selectedId" placeholder="选择楼栋" style="width: 240px" :disabled="caseActive" @change="goBuilding">
        <el-option
          v-for="item in buildings"
          :key="item.building_id"
          :label="`${item.type_cn} - ${item.name}`"
          :value="item.building_id"
        />
      </el-select>
    </div>

    <div class="card-grid grid-4" v-if="detail">
      <el-card class="metric-card">
        <div class="metric-label">楼栋类型</div>
        <div class="metric-value">{{ detail.type_cn }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">数据日用电</div>
        <div class="metric-value">{{ detail.today_electricity_kwh }}<span class="metric-unit">kWh</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">湖南迁移情景碳排</div>
        <div class="metric-value">{{ detail.today_co2_kg }}<span class="metric-unit">kgCO₂</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">平均相对占用指数</div>
        <div class="metric-value">{{ (detail.avg_occupancy_rate * 100).toFixed(1) }}<span class="metric-unit">%</span></div>
      </el-card>
    </div>

    <el-card class="chart-card">
      <div class="chart-title">小时级实测用电 / 相对占用指数曲线</div>
      <div ref="chartRef" class="chart"></div>
    </el-card>

    <el-card class="chart-card" v-if="detail">
      <div class="chart-title">楼栋解释</div>
      <div class="explain-box">
        {{ detail.name }}（原始英文名：{{ detail.source_name }}）。{{ detail.description }}
        当前峰值时间为 {{ detail.peak_time }}，峰值负荷 {{ detail.peak_power_kw }} kW。
        若出现低相对占用高用电，系统将在异常识别页给出可解释规则和人工复核建议。
      </div>
    </el-card>

    <div v-if="caseActive" class="case-next-action">
      <div>
        <strong>证据已确认</strong>
        <span>下一步使用与餐饮楼类型匹配的 S003 策略，计算 03:00—10:00 的情景潜力。</span>
      </div>
      <el-button type="primary" size="large" @click="goToScenario">进入策略推演</el-button>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { getBuildings, getBuilding, getBuildingTimeseries } from '../api'
import { buildCaseRoute, CASE_STUDY, isCaseStudyActive } from '../config/caseStudy'

const route = useRoute()
const router = useRouter()
const selectedId = ref(route.params.id || 'B001')
const buildings = ref([])
const detail = ref(null)
const series = ref([])
const chartRef = ref(null)
const error = ref('')
const caseActive = computed(() => isCaseStudyActive(route))
let chart = null

function goBuilding(id) {
  router.push(`/building/${id}`)
}

function goToScenario() {
  router.push(buildCaseRoute('scenario'))
}

function renderChart() {
  if (!chartRef.value) return
  if (!chart) chart = echarts.init(chartRef.value)
  const markData = caseActive.value
    ? ['04:00', '09:00'].map(time => {
      const point = series.value.find(item => item.timestamp.slice(11, 16) === time)
      return point ? { name: `异常 ${time}`, coord: [time, point.electricity_kwh], value: point.electricity_kwh } : null
    }).filter(Boolean)
    : []
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['实测用电 kWh', '相对占用指数 %'] },
    grid: { left: 65, right: 65, top: 50, bottom: 50 },
    xAxis: {
      type: 'category',
      data: series.value.map(item => item.timestamp.slice(11, 16))
    },
    yAxis: [
      { type: 'value', name: '实测用电 kWh' },
      { type: 'value', name: '相对占用指数 %', min: 0, max: 100 }
    ],
    series: [
      {
        name: '实测用电 kWh',
        type: 'line',
        smooth: true,
        data: series.value.map(item => item.electricity_kwh),
        markPoint: caseActive.value ? {
          symbolSize: 54,
          itemStyle: { color: '#dc2626' },
          label: { formatter: '{b}', fontSize: 10 },
          data: markData
        } : undefined
      },
      { name: '相对占用指数 %', type: 'line', yAxisIndex: 1, smooth: true, data: series.value.map(item => (item.occupancy_rate * 100).toFixed(1)) }
    ]
  })
}

async function loadData() {
  selectedId.value = caseActive.value ? CASE_STUDY.buildingId : (route.params.id || 'B001')
  error.value = ''
  try {
    const date = caseActive.value ? CASE_STUDY.date : undefined
    buildings.value = await getBuildings(date)
    detail.value = await getBuilding(selectedId.value, date)
    const timeseriesParams = caseActive.value
      ? { start: CASE_STUDY.dayStart, end: CASE_STUDY.dayEnd }
      : {}
    const res = await getBuildingTimeseries(selectedId.value, timeseriesParams)
    series.value = res.series || []
    await nextTick()
    renderChart()
  } catch (err) {
    error.value = '楼栋详情加载失败，请确认数据服务已启动且楼栋编号有效。'
    console.error(err)
  }
}

watch(() => [route.params.id, route.query.case], loadData)
onMounted(loadData)
</script>

<style scoped>
.case-next-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin-top: 14px;
  padding: 16px 18px;
  border: 1px solid #bfdbfe;
  border-radius: 12px;
  background: #eff6ff;
}

.case-next-action strong,
.case-next-action span {
  display: block;
}

.case-next-action strong {
  color: #1e3a8a;
}

.case-next-action span {
  margin-top: 5px;
  color: #475569;
}
</style>
