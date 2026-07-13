<template>
  <div class="page">
    <div class="page-title">用电预测</div>
    <div class="page-subtitle">基于历史同小时负荷和近期均值，输出未来 24 小时用电与碳排预测。</div>

    <div class="toolbar">
      <el-select v-model="selectedId" placeholder="选择楼栋" style="width: 260px">
        <el-option
          v-for="item in buildings"
          :key="item.building_id"
          :label="`${item.type_cn} - ${item.name}`"
          :value="item.building_id"
        />
      </el-select>
      <el-button type="primary" @click="loadPrediction">重新预测</el-button>
    </div>

    <div class="card-grid grid-3" v-if="prediction">
      <el-card class="metric-card">
        <div class="metric-label">模型</div>
        <div class="metric-value" style="font-size: 20px">{{ prediction.model_name }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">预测峰值时间</div>
        <div class="metric-value" style="font-size: 20px">{{ prediction.peak.peak_time.slice(5, 16) }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">预测峰值</div>
        <div class="metric-value">{{ prediction.peak.peak_kwh }}<span class="metric-unit">kWh</span></div>
      </el-card>
    </div>

    <el-card class="chart-card">
      <div class="chart-title">未来 24 小时预测曲线</div>
      <div ref="chartRef" class="chart"></div>
    </el-card>

    <el-card class="chart-card">
      <div class="chart-title">方法说明</div>
      <div class="explain-box">
        MVP 阶段使用“前一天同小时 + 近 7 次同小时均值”的加权基线模型，先保证可解释和可展示。
        后续可以替换为 RandomForest、LightGBM 或 LSTM，并加入温度、湿度、课程表和设备运行特征。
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

function renderChart() {
  if (!chartRef.value || !prediction.value) return
  const data = prediction.value.prediction
  const chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['预测用电', '预测碳排'] },
    grid: { left: 70, right: 70, top: 50, bottom: 50 },
    xAxis: { type: 'category', data: data.map(item => item.timestamp.slice(11, 16)) },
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
  prediction.value = await getPrediction(selectedId.value)
  await nextTick()
  renderChart()
}

async function init() {
  buildings.value = await getBuildings()
  await loadPrediction()
}

onMounted(init)
</script>
