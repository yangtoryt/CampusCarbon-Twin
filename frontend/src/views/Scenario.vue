<template>
  <div class="page">
    <div class="page-title">策略沙盘</div>
    <div class="page-subtitle">选择楼栋与调度策略，模拟策略前后的节电、减碳、削峰和舒适度影响。</div>

    <div class="toolbar">
      <el-select v-model="selectedBuildingId" placeholder="选择楼栋" style="width: 260px">
        <el-option
          v-for="item in buildings"
          :key="item.building_id"
          :label="`${item.type_cn} - ${item.name}`"
          :value="item.building_id"
        />
      </el-select>

      <el-select v-model="selectedScenarioId" placeholder="选择策略" style="width: 300px">
        <el-option
          v-for="item in scenarios"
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

    <el-card class="chart-card">
      <div class="chart-title">策略前后对比</div>
      <div ref="chartRef" class="chart"></div>
    </el-card>

    <el-card class="chart-card" v-if="result">
      <div class="chart-title">策略解释</div>
      <div class="explain-box">
        {{ result.explanation }}
        舒适度影响：{{ result.improvement.comfort_impact }}；
        执行风险：{{ result.improvement.risk_level }}。
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getBuildings, getScenarios, runScenario } from '../api'

const buildings = ref([])
const scenarios = ref([])
const selectedBuildingId = ref('B001')
const selectedScenarioId = ref('S001')
const result = ref(null)
const loading = ref(false)
const chartRef = ref(null)

function renderChart() {
  if (!chartRef.value || !result.value) return
  const chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['策略前', '策略后'] },
    grid: { left: 70, right: 24, top: 50, bottom: 50 },
    xAxis: {
      type: 'category',
      data: ['用电 kWh', '碳排 kgCO₂', '峰值 kW']
    },
    yAxis: { type: 'value' },
    series: [
      {
        name: '策略前',
        type: 'bar',
        data: [
          result.value.before.electricity_kwh,
          result.value.before.co2_kg,
          result.value.before.peak_power_kw
        ]
      },
      {
        name: '策略后',
        type: 'bar',
        data: [
          result.value.after.electricity_kwh,
          result.value.after.co2_kg,
          result.value.after.peak_power_kw
        ]
      }
    ]
  })
}

async function run() {
  loading.value = true
  result.value = await runScenario({
    building_id: selectedBuildingId.value,
    scenario_id: selectedScenarioId.value,
    params: {}
  })
  loading.value = false
  await nextTick()
  renderChart()
}

async function init() {
  buildings.value = await getBuildings()
  scenarios.value = await getScenarios()
  await run()
}

onMounted(init)
</script>
