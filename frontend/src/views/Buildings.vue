<template>
  <div class="page">
    <div class="page-title">楼栋列表</div>
    <div class="page-subtitle">展示不同类型楼栋的今日用电、碳排、占用率和异常状态。</div>

    <el-table :data="buildings" v-loading="loading" border>
      <el-table-column prop="building_id" label="编号" width="90" />
      <el-table-column prop="name" label="楼栋名称" />
      <el-table-column prop="type_cn" label="类型" width="100" />
      <el-table-column prop="area_m2" label="面积 m²" width="120" />
      <el-table-column prop="today_electricity_kwh" label="今日用电 kWh" width="150" sortable />
      <el-table-column prop="today_co2_kg" label="今日碳排 kgCO₂" width="160" sortable />
      <el-table-column label="占用率" width="130">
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
      <div class="chart-title">楼栋用电对比</div>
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
const chartRef = ref(null)

function renderChart() {
  if (!chartRef.value) return
  const chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['今日用电', '今日碳排'] },
    grid: { left: 70, right: 24, top: 50, bottom: 50 },
    xAxis: { type: 'category', data: buildings.value.map(item => item.type_cn) },
    yAxis: { type: 'value' },
    series: [
      { name: '今日用电', type: 'bar', data: buildings.value.map(item => item.today_electricity_kwh) },
      { name: '今日碳排', type: 'bar', data: buildings.value.map(item => item.today_co2_kg) }
    ]
  })
}

async function loadData() {
  loading.value = true
  buildings.value = await getBuildings()
  loading.value = false
  await nextTick()
  renderChart()
}

onMounted(loadData)
</script>
