<template>
  <div class="page">
    <div class="page-title">异常识别</div>
    <div class="page-subtitle">基于实测用电和 Wi-Fi 相对占用指数，识别低占用高用电、夜间待机和峰值异常。</div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />

    <el-table :data="anomalies" v-loading="loading" border size="small">
      <el-table-column prop="timestamp" label="时间" width="155" />
      <el-table-column prop="building_name" label="楼栋" width="85" />
      <el-table-column prop="anomaly_type_cn" label="异常类型" width="140" />
      <el-table-column label="等级" width="72">
        <template #default="{ row }">
          <span :class="row.severity === 'high' ? 'status-high' : 'status-warning'">{{ row.severity }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="current_kwh" label="当前 kWh" width="88" />
      <el-table-column prop="baseline_kwh" label="基准 kWh" width="88" />
      <el-table-column label="相对占用指数" width="120">
        <template #default="{ row }">
          {{ (row.occupancy_rate * 100).toFixed(1) }}%
        </template>
      </el-table-column>
      <el-table-column prop="reason" label="触发原因" min-width="190" />
      <el-table-column prop="suggested_action" label="建议动作" min-width="200" />
    </el-table>

    <el-card class="chart-card">
      <div class="chart-title">异常解释规则</div>
      <div class="explain-box">
        示例规则：如果相对占用指数低于 20%，且当前用电较历史同小时中位数高 30% 以上并达到最小绝对增量，则标记为“低相对占用高用电”。
        Wi-Fi 设备数可能因一人多设备而高估，也可能因未连接 Wi-Fi 而低估，因此告警只用于筛查，执行控制前必须人工复核。
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getAnomalies } from '../api'

const anomalies = ref([])
const loading = ref(false)
const error = ref('')

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    anomalies.value = await getAnomalies()
  } catch (err) {
    error.value = '异常数据加载失败，请确认数据服务已启动。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>
