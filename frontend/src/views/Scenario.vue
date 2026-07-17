<template>
  <div class="page">
    <div class="page-title">策略沙盘</div>
    <div class="page-subtitle">选择类型匹配的楼栋与策略，查看基于情景参数的节电、减碳和削峰原型估算。</div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />

    <div class="toolbar">
      <el-select v-model="selectedBuildingId" placeholder="选择楼栋" style="width: 260px" @change="onBuildingChange">
        <el-option
          v-for="item in buildings"
          :key="item.building_id"
          :label="`${item.type_cn} - ${item.name}`"
          :value="item.building_id"
        />
      </el-select>

      <el-select v-model="selectedScenarioId" placeholder="选择策略" style="width: 300px">
        <el-option
          v-for="item in compatibleScenarios"
          :key="item.scenario_id"
          :label="item.name"
          :value="item.scenario_id"
        />
      </el-select>

      <el-button type="primary" @click="run" :loading="loading">运行模拟</el-button>
    </div>

    <div v-if="result" class="card-grid grid-4">
      <el-card class="metric-card">
        <div class="metric-label">节电量</div>
        <div class="metric-value">{{ result.improvement.saving_kwh }}<span class="metric-unit">kWh</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">减碳量</div>
        <div class="metric-value">{{ result.improvement.co2_reduction_kg }}<span class="metric-unit">kgCO₂</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">峰值削减</div>
        <div class="metric-value">{{ result.improvement.peak_reduction_kw }}<span class="metric-unit">kW</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">推荐等级</div>
        <div class="metric-value">{{ result.improvement.recommendation_level }}</div>
      </el-card>
    </div>

    <el-card class="chart-card" v-if="result">
      <div class="chart-title">策略改善比例（统一百分比口径）</div>
      <div ref="chartRef" class="chart"></div>
    </el-card>

    <el-card class="chart-card" v-if="result">
      <div class="chart-title">核心创新、计算假设与适用边界</div>
      <div class="explain-box">
        <strong>核心创新：</strong>把公开实测负荷、楼栋类型和相对占用指数连接到可解释的策略沙盘。<br />
        <strong>估算性质：</strong>{{ result.estimate_type }}。{{ result.explanation }}<br />
        <strong>适用对象：</strong>{{ result.applicability }}<br />
        <strong>舒适度 / 风险：</strong>{{ result.improvement.comfort_impact }} / {{ result.improvement.risk_level }}。
        <ul class="assumption-list">
          <li v-for="item in result.assumptions" :key="item">{{ item }}</li>
        </ul>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getBuildings, getScenarios, runScenario } from '../api'

const buildings = ref([])
const scenarios = ref([])
const selectedBuildingId = ref('B001')
const selectedScenarioId = ref('S006')
const result = ref(null)
const loading = ref(false)
const error = ref('')
const chartRef = ref(null)

const selectedBuilding = computed(() => buildings.value.find(item => item.building_id === selectedBuildingId.value))
const compatibleScenarios = computed(() => {
  if (!selectedBuilding.value) return []
  return scenarios.value.filter(item => item.target_type === selectedBuilding.value.type)
})

function percentage(numerator, denominator) {
  return denominator > 0 ? ((numerator / denominator) * 100).toFixed(1) : 0
}

function renderChart() {
  if (!chartRef.value || !result.value) return
  const chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { show: false },
    grid: { left: 70, right: 24, top: 50, bottom: 50 },
    xAxis: {
      type: 'category',
      data: ['节电比例', '减碳比例', '削峰比例']
    },
    yAxis: { type: 'value', name: '%', min: 0, max: 30 },
    series: [
      {
        name: '改善比例',
        type: 'bar',
        data: [
          percentage(result.value.improvement.saving_kwh, result.value.before.electricity_kwh),
          percentage(result.value.improvement.co2_reduction_kg, result.value.before.co2_kg),
          (result.value.improvement.peak_reduction_rate * 100).toFixed(1)
        ],
        label: { show: true, position: 'top', formatter: '{c}%' }
      }
    ]
  })
}

function onBuildingChange() {
  const firstCompatible = compatibleScenarios.value[0]
  selectedScenarioId.value = firstCompatible?.scenario_id || ''
  result.value = null
}

async function run() {
  if (!selectedBuildingId.value || !selectedScenarioId.value) return
  loading.value = true
  error.value = ''
  try {
    result.value = await runScenario({
      building_id: selectedBuildingId.value,
      scenario_id: selectedScenarioId.value,
      params: {}
    })
    await nextTick()
    renderChart()
  } catch (err) {
    error.value = err.response?.data?.detail || '策略估算失败，请检查楼栋与策略是否匹配。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

async function init() {
  try {
    buildings.value = await getBuildings()
    scenarios.value = await getScenarios()
    onBuildingChange()
    await run()
  } catch (err) {
    error.value = '策略数据加载失败，请确认数据服务已启动。'
    console.error(err)
  }
}

onMounted(init)
</script>
