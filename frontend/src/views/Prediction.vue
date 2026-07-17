<template>
  <div class="page">
    <div class="page-title">用电预测</div>
    <div class="page-subtitle">基于 I-BLEND 实测历史同小时负荷，输出未来 24 小时可解释基线预测与真实历史留出指标。</div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />

    <div class="toolbar">
      <el-select v-model="selectedId" placeholder="选择楼栋" style="width: 260px">
        <el-option
          v-for="item in buildings"
          :key="item.building_id"
          :label="`${item.type_cn} - ${item.name}`"
          :value="item.building_id"
        />
      </el-select>
      <el-button type="primary" @click="loadPrediction" :loading="loading">重新预测</el-button>
    </div>

    <div class="card-grid grid-4" v-if="prediction">
      <el-card class="metric-card">
        <div class="metric-label">模型</div>
        <div class="metric-value" style="font-size: 20px">{{ prediction.model_name }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">留出回测 MAE</div>
        <div class="metric-value">{{ prediction.metrics.mae_kwh }}<span class="metric-unit">kWh</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">留出回测 MAPE</div>
        <div class="metric-value">
          {{ prediction.metrics.mape === null ? 'N/A' : (prediction.metrics.mape * 100).toFixed(1) }}
          <span v-if="prediction.metrics.mape !== null" class="metric-unit">%</span>
        </div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">预测峰值 / 时间</div>
        <div class="metric-value">{{ prediction.peak.peak_kwh }}<span class="metric-unit">kWh</span></div>
        <div class="metric-label">{{ prediction.peak.peak_time.slice(5, 16) }}</div>
      </el-card>
    </div>

    <el-card class="chart-card">
      <div class="chart-title">未来 24 小时预测曲线</div>
      <div ref="chartRef" class="chart"></div>
    </el-card>

    <el-card class="chart-card">
      <div class="chart-title">方法说明</div>
      <div class="explain-box">
        使用“前一天同小时 60% + 近 7 天同小时均值 40%”的可解释基线。
        {{ prediction?.metrics_note }} 回测区间为 {{ prediction?.metrics.evaluation_start }} 至 {{ prediction?.metrics.evaluation_end }}，
        共 {{ prediction?.metrics.sample_count }} 个小时；接近零的实测值不进入 MAPE 分母。
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getBuildings, getPrediction } from '../api'

const buildings = ref([])
const selectedId = ref('B001')
const prediction = ref(null)
const chartRef = ref(null)
const loading = ref(false)
const error = ref('')

function renderChart() {
  if (!chartRef.value || !prediction.value) return
  const data = prediction.value.prediction
  const chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['预测用电', '预测碳排'] },
    grid: { left: 70, right: 70, top: 50, bottom: 50 },
    xAxis: { type: 'category', data: data.map(item => item.timestamp.slice(5, 16)) },
    yAxis: [
      { type: 'value', name: 'kWh' },
      { type: 'value', name: 'kgCO₂' }
    ],
    series: [
      { name: '预测用电', type: 'line', smooth: true, data: data.map(item => item.predicted_kwh) },
      { name: '预测碳排', type: 'line', yAxisIndex: 1, smooth: true, data: data.map(item => item.predicted_co2_kg) }
    ]
  })
}

async function loadPrediction() {
  loading.value = true
  error.value = ''
  try {
    prediction.value = await getPrediction(selectedId.value)
    await nextTick()
    renderChart()
  } catch (err) {
    error.value = '预测失败，请确认该楼栋具有足够的连续历史数据。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

async function init() {
  try {
    buildings.value = await getBuildings()
    await loadPrediction()
  } catch (err) {
    error.value = '预测数据加载失败，请确认数据服务已启动。'
    console.error(err)
  }
}

onMounted(init)
</script>
