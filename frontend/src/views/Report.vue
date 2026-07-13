<template>
  <div class="page">
    <div class="page-title">低碳调度报告</div>
    <div class="page-subtitle">
      将总览、预测、异常识别与策略沙盘结果汇总为可提交、可截图、可讲解的管理建议。
    </div>

    <el-alert v-if="error" :title="error" type="error" show-icon style="margin-bottom: 14px" />

    <div class="report-actions">
      <el-button type="primary" @click="loadReport" :loading="loading">刷新报告</el-button>
      <el-button @click="printPage">打印 / 导出 PDF</el-button>
      <span class="report-tip">建议用于申报书截图和介绍视频最后总结页。</span>
    </div>

    <div class="card-grid grid-4" v-if="report">
      <el-card class="metric-card">
        <div class="metric-label">统计周期</div>
        <div class="metric-value small-value">{{ report.week_start }} 至 {{ report.week_end }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">本周总用电</div>
        <div class="metric-value">{{ report.total_electricity_kwh }}<span class="metric-unit">kWh</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">本周碳排放</div>
        <div class="metric-value">{{ report.total_co2_ton }}<span class="metric-unit">tCO₂</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">识别异常</div>
        <div class="metric-value">{{ report.anomaly_count }}<span class="metric-unit">条</span></div>
      </el-card>
    </div>

    <div class="card-grid grid-3" v-if="report">
      <el-card class="chart-card" style="grid-column: span 2">
        <div class="chart-title">高碳排楼栋排行</div>
        <div ref="topEmitterChartRef" class="chart"></div>
      </el-card>

      <el-card class="chart-card">
        <div class="chart-title">自动生成摘要</div>
        <div class="report-summary">{{ report.summary }}</div>

        <div class="report-section-title">项目解释</div>
        <div class="explain-box">
          本报告由平台根据楼栋能耗、碳排、异常识别与策略模拟结果自动生成。
          其价值不在于单纯展示历史数据，而在于把“监测结果”转化为“可执行调度建议”。
        </div>
      </el-card>
    </div>

    <el-card class="chart-card" v-if="report">
      <div class="chart-title">推荐低碳调度动作</div>
      <el-table :data="report.recommended_actions" border>
        <el-table-column prop="name" label="推荐动作" min-width="260" />
        <el-table-column prop="estimated_saving_kwh" label="预计节电 kWh" width="170" sortable />
        <el-table-column prop="estimated_co2_reduction_kg" label="预计减碳 kgCO₂" width="190" sortable />
        <el-table-column label="建议等级" width="120">
          <template #default="{ row }">
            <el-tag :type="row.estimated_co2_reduction_kg > 100 ? 'success' : 'warning'">
              {{ row.estimated_co2_reduction_kg > 100 ? '优先执行' : '可选执行' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card class="chart-card" v-if="report">
      <div class="chart-title">面向比赛评审的三句话</div>
      <ol class="pitch-list">
        <li>本平台不是普通能耗看板，而是面向高校园区的“碳数字孪生 + 用能策略沙盘”。</li>
        <li>平台把楼栋用电、占用率、建筑类型和碳因子结合起来，解释哪些楼栋为什么高耗能。</li>
        <li>平台能够模拟空调、照明、食堂、宿舍和充电桩等策略执行后的节电量、减碳量和削峰效果。</li>
      </ol>
    </el-card>

    <el-card class="chart-card" v-if="report">
      <div class="chart-title">后续接入路径</div>
      <el-steps :active="1" finish-status="success" align-center>
        <el-step title="MVP 原型" description="mock 数据 + 公开高校数据验证" />
        <el-step title="真实数据接入" description="楼栋电表、课表、人流、设备运行" />
        <el-step title="策略联动" description="空调、照明、充电桩、实验设备" />
        <el-step title="校园推广" description="形成高校低碳运行管理工具" />
      </el-steps>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getWeeklyReport } from '../api'

const loading = ref(false)
const error = ref('')
const report = ref(null)
const topEmitterChartRef = ref(null)

function renderTopEmitterChart() {
  if (!topEmitterChartRef.value || !report.value) return
  const data = report.value.top_emitters || []
  const chart = echarts.init(topEmitterChartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 80, right: 24, top: 40, bottom: 50 },
    xAxis: { type: 'category', data: data.map(item => item.name) },
    yAxis: { type: 'value', name: 'kgCO₂' },
    series: [{ name: '本周碳排', type: 'bar', barWidth: 34, data: data.map(item => item.co2_kg) }]
  })
}

async function loadReport() {
  loading.value = true
  error.value = ''
  try {
    report.value = await getWeeklyReport()
    await nextTick()
    renderTopEmitterChart()
  } catch (err) {
    error.value = '无法加载报告。请确认后端仍在运行：http://127.0.0.1:8000'
    console.error(err)
  } finally {
    loading.value = false
  }
}

function printPage() {
  window.print()
}

onMounted(loadReport)
</script>

<style scoped>
.report-actions { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
.report-tip { color: #64748b; font-size: 13px; }
.small-value { font-size: 17px; line-height: 1.4; }
.report-summary { font-size: 16px; line-height: 1.9; color: #1e293b; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px; }
.report-section-title { margin-top: 16px; font-weight: 700; color: #334155; }
.pitch-list { margin: 0; padding-left: 22px; line-height: 2; color: #334155; }

@media print {
  .sidebar, .topbar, .report-actions { display: none !important; }
  .main { padding: 0 !important; }
  .page { padding: 0 !important; background: white !important; }
  .chart-card, .metric-card { break-inside: avoid; }
}
</style>
