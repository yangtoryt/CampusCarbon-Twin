<template>
  <div class="page report-page">
    <div class="page-title">低碳调度报告</div>
    <div class="page-subtitle">
      汇总 I-BLEND 公开实测用电、规则异常与情景策略结果；本页为原型验证报告，不是目标学校碳核查报告。
    </div>

    <el-alert v-if="error" :title="error" type="error" show-icon style="margin-bottom: 14px" />
    <el-alert
      v-if="report?.dataset"
      class="source-note"
      type="info"
      :closable="false"
      show-icon
      title="数据与核算边界"
      description="实测用电来自印度 IIIT-D；相对占用指数来自 Wi-Fi 设备连接；碳排按湖南 2022 电力因子作迁移情景换算。"
    />

    <div class="report-actions">
      <el-button type="primary" @click="loadReport" :loading="loading">刷新报告</el-button>
      <el-button @click="printPage">打印 / 导出 PDF</el-button>
      <span class="report-tip">
        {{ caseActive ? '当前仅显示固定案例；退出案例推演后可查看全周期周报。' : '建议用于申报书截图和介绍视频最后总结页。' }}
      </span>
    </div>

    <section v-if="caseActive && caseResult" class="case-report-summary">
      <div class="case-report-heading">
        <div>
          <div class="case-report-eyebrow">案例推演结果</div>
          <h2>{{ CASE_STUDY.title }}</h2>
          <p>{{ CASE_STUDY.date }} · {{ CASE_STUDY.startTime.slice(11, 16) }}—{{ CASE_STUDY.endTime.slice(11, 16) }} · {{ caseResult.scenario_name }}</p>
        </div>
        <el-tag type="warning" effect="dark">参数化情景估算</el-tag>
      </div>

      <div class="card-grid grid-4">
        <el-card class="metric-card">
          <div class="metric-label">区间实测用电</div>
          <div class="metric-value">{{ caseResult.before.electricity_kwh }}<span class="metric-unit">kWh</span></div>
        </el-card>
        <el-card class="metric-card">
          <div class="metric-label">潜在节电量</div>
          <div class="metric-value">{{ caseResult.improvement.saving_kwh }}<span class="metric-unit">kWh</span></div>
        </el-card>
        <el-card class="metric-card">
          <div class="metric-label">情景减碳量</div>
          <div class="metric-value">{{ caseResult.improvement.co2_reduction_kg }}<span class="metric-unit">kgCO₂</span></div>
        </el-card>
        <el-card class="metric-card">
          <div class="metric-label">情景削峰</div>
          <div class="metric-value">{{ caseResult.improvement.peak_reduction_kw }}<span class="metric-unit">kW</span></div>
        </el-card>
      </div>

      <div class="explain-box case-report-boundary">
        <strong>证据链：</strong>I-BLEND 实测历史数据 → 规则异常证据 → 固定策略参数 → 情景潜力结果。
        降幅 {{ (caseResult.improvement.peak_reduction_rate * 100).toFixed(0) }}% 未经现场设备控制实验验证，本报告不把估算写成实际节能。
      </div>
    </section>

    <div class="card-grid grid-4" v-if="report && !caseActive">
      <el-card class="metric-card">
        <div class="metric-label">统计周期</div>
        <div class="metric-value small-value">{{ report.week_start }} 至 {{ report.week_end }}</div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">原型周期总用电</div>
        <div class="metric-value">{{ report.total_electricity_kwh }}<span class="metric-unit">kWh</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">湖南迁移情景碳排</div>
        <div class="metric-value">{{ report.total_co2_ton }}<span class="metric-unit">tCO₂</span></div>
      </el-card>
      <el-card class="metric-card">
        <div class="metric-label">识别异常</div>
        <div class="metric-value">{{ report.anomaly_count }}<span class="metric-unit">条</span></div>
      </el-card>
    </div>

    <div class="card-grid grid-3" v-if="report && !caseActive">
      <el-card class="chart-card" style="grid-column: span 2">
        <div class="chart-title">高碳排楼栋排行</div>
        <div ref="topEmitterChartRef" class="chart screen-only"></div>
        <table class="print-only print-rank-table">
          <thead><tr><th>楼栋</th><th>情景碳排 (kgCO₂)</th></tr></thead>
          <tbody>
            <tr v-for="item in report.top_emitters" :key="item.building_id">
              <td>{{ item.name }}</td><td>{{ item.co2_kg }}</td>
            </tr>
          </tbody>
        </table>
      </el-card>

      <el-card class="chart-card">
        <div class="chart-title">自动生成摘要</div>
        <div class="report-summary">{{ report.summary }}</div>

        <div class="report-section-title">项目解释</div>
        <div class="explain-box">
          本报告由平台根据楼栋能耗、碳排、异常识别与策略模拟结果自动生成。
          其价值在于把“监测结果”转化为“可复核的调度候选建议”；任何真实控制都需要目标学校现场数据和安全审批。
        </div>
        <div class="explain-box" style="margin-top: 12px">{{ report.estimate_basis }}</div>
      </el-card>
    </div>

    <el-card class="chart-card" v-if="report && !caseActive">
      <div class="chart-title">推荐低碳调度动作</div>
      <el-table :data="report.recommended_actions" border>
        <el-table-column prop="name" label="推荐动作" min-width="260" />
        <el-table-column prop="estimated_saving_kwh" label="潜在节电 kWh" width="170" sortable />
        <el-table-column prop="estimated_co2_reduction_kg" label="情景减碳 kgCO₂" width="190" sortable />
        <el-table-column label="建议等级" width="120">
          <template #default="{ row }">
            <el-tag :type="row.estimated_co2_reduction_kg > 100 ? 'success' : 'warning'">
              {{ row.estimated_co2_reduction_kg > 100 ? '优先执行' : '可选执行' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card class="chart-card" v-if="report && !caseActive">
      <div class="chart-title">面向比赛评审的三句话</div>
      <ol class="pitch-list">
        <li>本平台不是普通能耗看板，而是面向高校园区的“碳数字孪生 + 用能策略沙盘”。</li>
        <li>平台把实测用电、相对占用指数、建筑类型和情景碳因子结合起来，筛查楼栋高耗能问题。</li>
        <li>平台可按透明情景参数估算空调、照明、餐饮和宿舍策略的节电、减碳与削峰潜力。</li>
      </ol>
    </el-card>

    <el-card class="chart-card" v-if="report && !caseActive">
      <div class="chart-title">可扩展路径（不作为本次展示完成条件）</div>
      <el-steps :active="2" finish-status="success" align-center>
        <el-step title="功能原型" description="基础功能闭环已完成" />
        <el-step title="公开实测验证" description="I-BLEND 已接入并完成质量核验" />
        <el-step title="目标校园接入" description="电表、人流、课表和设备数据" />
        <el-step title="控制实证" description="经审批开展策略试验与节能量核证" />
      </el-steps>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import { getWeeklyReport, runScenario } from '../api'
import { CASE_STUDY, isCaseStudyActive } from '../config/caseStudy'

const route = useRoute()
const loading = ref(false)
const error = ref('')
const report = ref(null)
const caseResult = ref(null)
const topEmitterChartRef = ref(null)
const caseActive = computed(() => isCaseStudyActive(route))
let topEmitterChart = null

function renderTopEmitterChart() {
  if (!topEmitterChartRef.value || !report.value) return
  const data = report.value.top_emitters || []
  if (!topEmitterChart) topEmitterChart = echarts.init(topEmitterChartRef.value)
  topEmitterChart.setOption({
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
    const reportPromise = getWeeklyReport()
    const casePromise = caseActive.value
      ? runScenario({
        building_id: CASE_STUDY.buildingId,
        scenario_id: CASE_STUDY.scenarioId,
        start_time: CASE_STUDY.startTime,
        end_time: CASE_STUDY.endTime,
        params: {}
      })
      : Promise.resolve(null)
    const [reportResult, caseStudyResult] = await Promise.all([reportPromise, casePromise])
    report.value = reportResult
    caseResult.value = caseStudyResult
    await nextTick()
    renderTopEmitterChart()
  } catch (err) {
    error.value = '无法加载报告，请确认数据服务已启动。'
    console.error(err)
  } finally {
    loading.value = false
  }
}

function printPage() {
  window.print()
}

function resizeForPrint() {
  requestAnimationFrame(() => topEmitterChart?.resize())
}

onMounted(() => {
  window.addEventListener('beforeprint', resizeForPrint)
  window.addEventListener('afterprint', resizeForPrint)
  loadReport()
})

watch(() => route.query.case, loadReport)

onBeforeUnmount(() => {
  window.removeEventListener('beforeprint', resizeForPrint)
  window.removeEventListener('afterprint', resizeForPrint)
  topEmitterChart?.dispose()
})
</script>

<style scoped>
.report-actions { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
.report-tip { color: #64748b; font-size: 13px; }
.small-value { font-size: 17px; line-height: 1.4; }
.report-summary { font-size: 16px; line-height: 1.9; color: #1e293b; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px; }
.report-section-title { margin-top: 16px; font-weight: 700; color: #334155; }
.pitch-list { margin: 0; padding-left: 22px; line-height: 2; color: #334155; }
.case-report-summary { margin-bottom: 14px; padding: 18px; border: 1px solid #fde68a; border-radius: 12px; background: #fffbeb; }
.case-report-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; }
.case-report-heading h2 { margin: 4px 0 6px; color: #78350f; font-size: 20px; }
.case-report-heading p { margin: 0 0 14px; color: #92400e; }
.case-report-eyebrow { color: #b45309; font-size: 12px; font-weight: 800; letter-spacing: 0.08em; }
.case-report-boundary { margin-top: 14px; background: #ffffff; }
</style>
