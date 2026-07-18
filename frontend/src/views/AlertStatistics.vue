<template>
  <div class="page alert-stat-page">
    <div class="page-heading-row">
      <div>
        <div class="page-title">告警统计</div>
        <div class="page-subtitle">对完整数据窗口逐日运行同一套可解释规则，观察规则触发时间、类型、等级和楼栋分布。</div>
      </div>
      <div class="date-filter">
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          value-format="YYYY-MM-DD"
          format="YYYY-MM-DD"
          range-separator="至"
          :clearable="false"
        />
        <el-button type="primary" :loading="loading" @click="loadStatistics">重新统计</el-button>
      </div>
    </div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />
    <el-alert
      class="source-note"
      type="warning"
      :closable="false"
      show-icon
      title="这里统计的是规则触发，不是设备故障、工单或已经处置的事件"
      :description="statistics.definitions?.resolution"
    />

    <div class="card-grid grid-4" v-loading="loading">
      <el-card class="metric-card alert-total">
        <div class="metric-label">窗口规则触发</div>
        <div class="metric-value">{{ statistics.summary?.total ?? '-' }}<span class="metric-unit">条</span></div>
        <div class="metric-caption">{{ statistics.window?.days || '-' }} 个原型数据日</div>
      </el-card>
      <el-card class="metric-card high-card">
        <div class="metric-label">高优先级</div>
        <div class="metric-value">{{ statistics.summary?.high ?? '-' }}<span class="metric-unit">条</span></div>
        <div class="metric-caption">需优先人工复核，不等同故障</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">受影响楼栋</div>
        <div class="metric-value">{{ statistics.summary?.affected_buildings ?? '-' }}<span class="metric-unit">栋</span></div>
        <div class="metric-caption">按规则触发去重</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">触发规则类型</div>
        <div class="metric-value">{{ statistics.summary?.rule_count ?? '-' }}<span class="metric-unit">类</span></div>
        <div class="metric-caption">固定阈值与历史同小时基线</div>
      </el-card>
    </div>

    <div class="alert-grid">
      <el-card class="chart-card timeline-card">
        <div class="panel-heading">
          <div>
            <div class="chart-title">逐日规则触发趋势</div>
            <div class="chart-subtitle">高、中优先级堆叠；零值日期同样保留</div>
          </div>
          <el-tag effect="plain">{{ statistics.window?.start }}—{{ statistics.window?.end }}</el-tag>
        </div>
        <div ref="timelineChartRef" class="chart"></div>
      </el-card>
      <el-card class="chart-card type-card">
        <div class="chart-title">异常类型构成</div>
        <div class="chart-subtitle">用于判断应先复核哪一类运行问题</div>
        <div ref="typeChartRef" class="chart"></div>
      </el-card>
    </div>

    <el-card class="chart-card building-card">
      <div class="panel-heading">
        <div>
          <div class="chart-title">楼栋告警画像</div>
          <div class="chart-subtitle">规则触发次数按楼栋汇总，不能直接解释为设备健康度排名</div>
        </div>
        <el-button text type="primary" @click="$router.push('/anomalies')">查看单日异常诊断</el-button>
      </div>
      <div class="building-layout">
        <div ref="buildingChartRef" class="small-chart"></div>
        <el-table :data="statistics.by_building || []" border stripe size="small" max-height="280">
          <el-table-column prop="building_id" label="编号" width="75" />
          <el-table-column prop="building_name" label="楼栋" min-width="100" />
          <el-table-column prop="total" label="触发总数" width="100" sortable />
          <el-table-column prop="high" label="高优先级" width="100" sortable />
          <el-table-column label="高优占比" width="100">
            <template #default="{ row }">{{ row.total ? ((row.high / row.total) * 100).toFixed(1) : '0.0' }}%</template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>

    <el-card class="chart-card detail-card">
      <div class="panel-heading">
        <div>
          <div class="chart-title">规则触发明细</div>
          <div class="chart-subtitle">保留触发时点、历史基准、相对占用和建议复核动作</div>
        </div>
        <el-select v-model="severityFilter" clearable placeholder="全部等级" style="width: 140px">
          <el-option label="高优先级" value="high" />
          <el-option label="中优先级" value="medium" />
        </el-select>
      </div>
      <el-table :data="filteredAlerts" border stripe size="small" max-height="430">
        <el-table-column prop="timestamp" label="时间" width="155" fixed />
        <el-table-column prop="building_name" label="楼栋" width="95" />
        <el-table-column prop="anomaly_type_cn" label="规则类型" min-width="150" />
        <el-table-column label="优先级" width="92">
          <template #default="{ row }"><el-tag :type="row.severity === 'high' ? 'danger' : 'warning'" effect="plain">{{ row.severity === 'high' ? '高' : '中' }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="current_kwh" label="当前 kWh" width="100" />
        <el-table-column prop="baseline_kwh" label="基准 kWh" width="100" />
        <el-table-column label="相对占用" width="100">
          <template #default="{ row }">{{ (Number(row.occupancy_rate) * 100).toFixed(0) }}%</template>
        </el-table-column>
        <el-table-column prop="reason" label="触发原因" min-width="250" />
        <el-table-column prop="suggested_action" label="建议复核" min-width="280" />
      </el-table>
    </el-card>

    <el-card class="chart-card definition-card">
      <div class="chart-title">统计口径</div>
      <div class="definition-grid">
        <div><span>统计对象</span><strong>{{ statistics.definitions?.statistic }}</strong></div>
        <div><span>等级含义</span><strong>{{ statistics.definitions?.severity }}</strong></div>
        <div><span>明确缺口</span><strong>{{ statistics.definitions?.resolution }}</strong></div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { getAlertStatistics } from '../api'

const statistics = ref({ daily: [], by_type: [], by_building: [], alerts: [], definitions: {} })
const dateRange = ref([])
const severityFilter = ref('')
const loading = ref(false)
const error = ref('')
const timelineChartRef = ref(null)
const typeChartRef = ref(null)
const buildingChartRef = ref(null)
let timelineChart
let typeChart
let buildingChart

const filteredAlerts = computed(() => severityFilter.value
  ? (statistics.value.alerts || []).filter(item => item.severity === severityFilter.value)
  : (statistics.value.alerts || []))

function renderCharts() {
  const daily = statistics.value.daily || []
  if (timelineChartRef.value && daily.length) {
    timelineChart ||= echarts.init(timelineChartRef.value)
    timelineChart.setOption({
      color: ['#dc2626', '#f59e0b'],
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
      legend: { top: 0, data: ['高优先级', '中优先级'] },
      grid: { left: 45, right: 22, top: 48, bottom: 42 },
      xAxis: { type: 'category', data: daily.map(item => item.date.slice(5)), axisLabel: { rotate: 35 } },
      yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: '#eef2f7' } } },
      series: [
        { name: '高优先级', type: 'bar', stack: 'alerts', data: daily.map(item => item.high), barMaxWidth: 25 },
        { name: '中优先级', type: 'bar', stack: 'alerts', data: daily.map(item => item.medium), barMaxWidth: 25 }
      ]
    }, true)
  }
  const types = statistics.value.by_type || []
  if (typeChartRef.value && types.length) {
    typeChart ||= echarts.init(typeChartRef.value)
    typeChart.setOption({
      color: ['#f59e0b', '#dc2626', '#2563eb', '#7c3aed'],
      tooltip: { trigger: 'item', formatter: '{b}<br/>{c} 条 · {d}%' },
      legend: { type: 'scroll', bottom: 0 },
      series: [{ type: 'pie', radius: ['42%', '68%'], center: ['50%', '43%'], label: { formatter: '{b}\n{c}' }, data: types.map(item => ({ name: item.anomaly_type_cn, value: item.total })) }]
    }, true)
  }
  const buildings = statistics.value.by_building || []
  if (buildingChartRef.value && buildings.length) {
    buildingChart ||= echarts.init(buildingChartRef.value)
    buildingChart.setOption({
      color: ['#f59e0b'],
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
      grid: { left: 76, right: 22, top: 14, bottom: 28 },
      xAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: '#eef2f7' } } },
      yAxis: { type: 'category', inverse: true, data: buildings.map(item => item.building_name) },
      series: [{ type: 'bar', data: buildings.map(item => item.total), barMaxWidth: 20, label: { show: true, position: 'right' } }]
    }, true)
  }
}

async function loadStatistics() {
  loading.value = true
  error.value = ''
  try {
    const params = dateRange.value?.length === 2
      ? { start_date: dateRange.value[0], end_date: dateRange.value[1] }
      : {}
    statistics.value = await getAlertStatistics(params)
    dateRange.value = [statistics.value.window.start, statistics.value.window.end]
    await nextTick()
    renderCharts()
  } catch (err) {
    error.value = err.response?.data?.detail || err.message || '告警统计加载失败'
  } finally {
    loading.value = false
  }
}

function resizeCharts() {
  timelineChart?.resize()
  typeChart?.resize()
  buildingChart?.resize()
}

onMounted(() => {
  loadStatistics()
  window.addEventListener('resize', resizeCharts)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeCharts)
  timelineChart?.dispose()
  typeChart?.dispose()
  buildingChart?.dispose()
})
</script>

<style scoped>
.page-heading-row, .panel-heading { display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; }
.date-filter { display: flex; gap: 10px; }
.metric-caption, .chart-subtitle { margin-top: 7px; color: #94a3b8; font-size: 12px; }
.alert-total { border-top: 3px solid #f59e0b; }
.high-card { border-top: 3px solid #dc2626; }
.alert-grid { display: grid; grid-template-columns: minmax(0, 1.7fr) minmax(340px, 1fr); gap: 14px; }
.building-layout { display: grid; grid-template-columns: minmax(320px, .85fr) minmax(440px, 1.15fr); gap: 20px; align-items: center; }
.definition-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.definition-grid > div { padding: 13px 14px; border-radius: 8px; background: #f8fafc; border: 1px solid #e2e8f0; }
.definition-grid span, .definition-grid strong { display: block; }
.definition-grid span { color: #2563eb; font-size: 12px; font-weight: 800; }
.definition-grid strong { margin-top: 7px; color: #475569; font-size: 13px; line-height: 1.6; }
@media (max-width: 1100px) {
  .page-heading-row { flex-direction: column; }
  .alert-grid, .building-layout, .definition-grid { grid-template-columns: 1fr; }
}
</style>
