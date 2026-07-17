<template>
  <div class="page">
    <div class="page-title">楼栋列表</div>
    <div class="page-subtitle">展示 7 栋 I-BLEND 楼栋在原型数据日的实测用电、相对占用指数和异常状态。</div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />

    <el-table :data="buildings" v-loading="loading" border>
      <el-table-column prop="building_id" label="编号" width="90" />
      <el-table-column prop="name" label="楼栋名称" />
      <el-table-column prop="type_cn" label="类型" width="100" />
      <el-table-column prop="area_m2" label="面积 m²" width="120" />
      <el-table-column prop="today_electricity_kwh" label="数据日用电 kWh" width="160" sortable />
      <el-table-column prop="today_co2_kg" label="情景碳排 kgCO₂" width="160" sortable />
      <el-table-column label="相对占用指数" width="150">
        <template #default="{ row }">
          {{ (row.current_occupancy_rate * 100).toFixed(1) }}%
        </template>
      </el-table-column>
      <el-table-column label="状态" width="110">
        <template #default="{ row }">
          <span :class="row.status === 'warning' ? 'status-warning' : 'status-normal'">
            {{ row.status === 'warning' ? '预警' : '正常' }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="anomaly_count" label="异常数" width="90" />
      <el-table-column label="操作" width="130">
        <template #default="{ row }">
          <el-button type="primary" size="small" @click="$router.push(`/building/${row.building_id}`)">
            查看详情
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-card class="chart-card">
      <div class="chart-title">楼栋用电与情景碳排对比（双轴）</div>
      <div ref="chartRef" class="chart"></div>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getBuildings } from '../api'

const buildings = ref([])
const loading = ref(false)
const error = ref('')
const chartRef = ref(null)

function renderChart() {
  if (!chartRef.value) return
  const chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['数据日用电', '情景碳排'] },
    grid: { left: 70, right: 24, top: 50, bottom: 50 },
    xAxis: { type: 'category', data: buildings.value.map(item => item.name) },
    yAxis: [
      { type: 'value', name: '用电 kWh' },
      { type: 'value', name: '情景碳排 kgCO₂' }
    ],
    series: [
      { name: '数据日用电', type: 'bar', data: buildings.value.map(item => item.today_electricity_kwh) },
      { name: '情景碳排', type: 'line', yAxisIndex: 1, data: buildings.value.map(item => item.today_co2_kg) }
    ]
  })
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    buildings.value = await getBuildings()
    await nextTick()
    renderChart()
  } catch (err) {
    error.value = '楼栋数据加载失败，请确认数据服务已启动。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>
