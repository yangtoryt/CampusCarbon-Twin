<template>
  <div class="page">
    <div class="page-title">异常识别</div>
    <div class="page-subtitle">识别低占用高用电、夜间待机、食堂非饭点高负荷和峰值异常。</div>

    <el-table :data="anomalies" v-loading="loading" border>
      <el-table-column prop="timestamp" label="时间" width="170" />
      <el-table-column prop="building_name" label="楼栋" width="160" />
      <el-table-column prop="anomaly_type_cn" label="异常类型" width="150" />
      <el-table-column label="等级" width="90">
        <template #default="{ row }">
          <span :class="row.severity === 'high' ? 'status-high' : 'status-warning'">{{ row.severity }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="current_kwh" label="当前 kWh" width="110" />
      <el-table-column prop="baseline_kwh" label="基准 kWh" width="110" />
      <el-table-column label="占用率" width="100">
        <template #default="{ row }">
          {{ (row.occupancy_rate * 100).toFixed(1) }}%
        </template>
      </el-table-column>
      <el-table-column prop="reason" label="触发原因" min-width="260" />
      <el-table-column prop="suggested_action" label="建议动作" min-width="220" />
    </el-table>

    <el-card class="chart-card">
      <div class="chart-title">异常解释规则</div>
      <div class="explain-box">
        示例规则：如果楼栋占用率低于 20%，但当前用电高于历史同类时段均值 30% 以上，则标记为“低占用高用电”。
        这类规则能直接支撑比赛演示，因为它不仅报警，还能解释为什么报警。
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getAnomalies } from '../api'

const anomalies = ref([])
const loading = ref(false)

async function loadData() {
  loading.value = true
  anomalies.value = await getAnomalies()
  loading.value = false
}

onMounted(loadData)
</script>
