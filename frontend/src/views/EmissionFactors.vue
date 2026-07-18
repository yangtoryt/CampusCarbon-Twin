<template>
  <div class="page factor-page">
    <div class="page-heading-row">
      <div>
        <div class="page-title">排放因子证据库</div>
        <div class="page-subtitle">集中展示因子数值、适用地域、官方文件、核验日期和迁移使用边界。</div>
      </div>
      <el-tag v-if="activeFactor" type="success" effect="dark" size="large">当前启用：{{ activeFactor.factor_id }}</el-tag>
    </div>

    <el-alert v-if="error" class="source-note" :title="error" type="error" show-icon />
    <el-alert
      class="source-note"
      type="warning"
      :closable="false"
      show-icon
      title="官方因子真实可查，但本项目的组合结果仍是跨地域、跨年份迁移情景"
      :description="factorData.evidence_note"
    />

    <div class="factor-hero" v-loading="loading">
      <el-card class="active-factor-card">
        <div class="factor-label">当前核算因子</div>
        <div class="factor-number">{{ formatNumber(activeFactor?.factor_kg_per_kwh, 4) }}<span>kgCO₂/kWh</span></div>
        <div class="factor-meta">
          <el-tag effect="plain">{{ activeFactor?.region }}</el-tag>
          <el-tag effect="plain">{{ activeFactor?.year }} 年</el-tag>
          <el-tag type="success" effect="plain">{{ activeFactor?.evidence_level }}</el-tag>
        </div>
        <div class="formula">{{ factorData.formula }}</div>
      </el-card>

      <el-card class="comparison-card">
        <div class="chart-title">因子差异提示</div>
        <div class="comparison-row">
          <div><span>湖南省级平均</span><strong>{{ formatNumber(hunanFactor?.factor_kg_per_kwh, 4) }}</strong></div>
          <div class="versus">VS</div>
          <div><span>全国平均</span><strong>{{ formatNumber(nationalFactor?.factor_kg_per_kwh, 4) }}</strong></div>
        </div>
        <div class="difference-note">
          同一用电量采用全国因子时，结果比湖南因子约
          <strong>{{ signedPercent(factorDifference) }}</strong>。因子选择会直接影响碳排结果，必须随结果一并披露。
        </div>
      </el-card>
    </div>

    <el-card class="chart-card evidence-table-card">
      <div class="panel-heading">
        <div>
          <div class="chart-title">因子版本与来源</div>
          <div class="chart-subtitle">只收录能够回到公开来源文件的因子；当前默认值与后端核算完全一致</div>
        </div>
        <el-tag effect="plain">{{ factorData.factors?.length || 0 }} 条因子记录</el-tag>
      </div>
      <el-table :data="factorData.factors || []" border stripe size="small">
        <el-table-column label="状态" width="84">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" effect="plain">{{ row.is_active ? '启用' : '备选' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="factor_id" label="因子编号" width="150" />
        <el-table-column prop="region" label="地域" width="80" />
        <el-table-column prop="year" label="年份" width="76" />
        <el-table-column prop="factor_kg_per_kwh" label="kgCO₂/kWh" width="125" />
        <el-table-column prop="factor_type" label="因子类型" min-width="190" />
        <el-table-column prop="document_no" label="文件编号" width="150" />
        <el-table-column label="证据" width="100">
          <template #default="{ row }"><span class="verified">{{ row.verification_status }}</span></template>
        </el-table-column>
        <el-table-column prop="last_verified_on" label="核验日期" width="110" />
        <el-table-column label="原文" width="90" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" tag="a" :href="row.source_url" target="_blank" rel="noreferrer">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <div class="evidence-grid">
      <el-card class="chart-card source-card">
        <div class="evidence-step">01 · 活动数据证据</div>
        <h3>I-BLEND / IIIT-D</h3>
        <p>7 栋楼的小时用电由公开智能电表数据处理获得，原始压缩包已完成大小与 MD5 核验。</p>
        <div class="evidence-tags"><el-tag type="success">公开实测</el-tag><el-tag effect="plain">CC0 1.0</el-tag></div>
        <a :href="factorData.dataset?.collection_url" target="_blank" rel="noreferrer">打开数据集来源 →</a>
      </el-card>
      <el-card class="chart-card source-card">
        <div class="evidence-step">02 · 因子证据</div>
        <h3>{{ activeFactor?.document_title }}</h3>
        <p>{{ activeFactor?.source }}于 {{ activeFactor?.published_on }} 发布；湖南省级电力平均因子为 0.4900 kgCO₂/kWh。</p>
        <div class="evidence-tags"><el-tag type="success">官方发布</el-tag><el-tag effect="plain">{{ activeFactor?.document_no }}</el-tag></div>
        <a :href="activeFactor?.source_url" target="_blank" rel="noreferrer">打开官方公告 →</a>
      </el-card>
      <el-card class="chart-card source-card boundary-card">
        <div class="evidence-step">03 · 结果证据等级</div>
        <h3>迁移情景计算</h3>
        <p>{{ factorData.inventory_boundary }}</p>
        <div class="evidence-tags"><el-tag type="warning">非正式盘查</el-tag><el-tag effect="plain">范围2外购电力</el-tag></div>
        <router-link to="/carbon-ledger">查看碳排放台账 →</router-link>
      </el-card>
    </div>

    <el-card class="chart-card audit-card">
      <div class="chart-title">评委复核时可以问的三个问题</div>
      <div class="audit-list">
        <div><strong>数值从哪里来？</strong><span>活动数据来自 I-BLEND，因子来自生态环境部、国家统计局公告。</span></div>
        <div><strong>公式是什么？</strong><span>外购电力 kWh × 省级电力平均因子 kgCO₂/kWh，并按日、楼栋汇总。</span></div>
        <div><strong>结果能说明什么？</strong><span>说明平台具备可追溯核算能力；不能证明参赛学校已完成正式碳盘查或实现实际减排。</span></div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { getEmissionFactors } from '../api'

const factorData = ref({ factors: [], dataset: {} })
const loading = ref(false)
const error = ref('')

const activeFactor = computed(() => factorData.value.factors?.find(item => item.is_active))
const hunanFactor = computed(() => factorData.value.factors?.find(item => item.factor_id === 'EF_HUNAN_2022'))
const nationalFactor = computed(() => factorData.value.factors?.find(item => item.factor_id === 'EF_CN_2022'))
const factorDifference = computed(() => {
  const hunan = Number(hunanFactor.value?.factor_kg_per_kwh)
  const national = Number(nationalFactor.value?.factor_kg_per_kwh)
  return hunan > 0 && Number.isFinite(national) ? (national / hunan - 1) * 100 : null
})

function formatNumber(value, digits = 2) {
  return value === null || value === undefined
    ? '-'
    : Number(value).toLocaleString('zh-CN', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

function signedPercent(value) {
  if (value === null || value === undefined) return '-'
  return `${value >= 0 ? '+' : ''}${Number(value).toFixed(1)}%`
}

async function loadFactors() {
  loading.value = true
  error.value = ''
  try {
    factorData.value = await getEmissionFactors()
  } catch (err) {
    error.value = err.response?.data?.detail || err.message || '排放因子证据加载失败'
  } finally {
    loading.value = false
  }
}

onMounted(loadFactors)
</script>

<style scoped>
.page-heading-row, .panel-heading { display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; }
.factor-hero { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(340px, 0.8fr); gap: 14px; }
.active-factor-card { color: white; border: 0; background: linear-gradient(135deg, #0f766e, #0f4c5c); }
.active-factor-card :deep(.el-card__body) { padding: 24px; }
.factor-label { color: #ccfbf1; font-size: 13px; font-weight: 700; }
.factor-number { margin: 10px 0 14px; font-size: 42px; font-weight: 900; }
.factor-number span { margin-left: 8px; font-size: 14px; font-weight: 500; color: #ccfbf1; }
.factor-meta { display: flex; gap: 8px; }
.formula { margin-top: 20px; padding: 12px 14px; border: 1px solid rgba(255,255,255,.22); border-radius: 8px; background: rgba(255,255,255,.08); line-height: 1.6; }
.comparison-card :deep(.el-card__body) { padding: 24px; }
.comparison-row { display: grid; grid-template-columns: 1fr 44px 1fr; align-items: center; margin: 24px 0; text-align: center; }
.comparison-row span, .comparison-row strong { display: block; }
.comparison-row span { color: #64748b; font-size: 12px; }
.comparison-row strong { margin-top: 7px; color: #172554; font-size: 28px; }
.versus { color: #94a3b8; font-size: 12px; font-weight: 800; }
.difference-note { padding: 11px 13px; border-radius: 8px; background: #fff7ed; color: #9a3412; font-size: 13px; line-height: 1.6; }
.chart-subtitle { margin-top: 6px; color: #94a3b8; font-size: 12px; }
.verified { color: #059669; font-weight: 700; }
.evidence-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.source-card { height: calc(100% - 14px); }
.source-card :deep(.el-card__body) { display: flex; flex-direction: column; min-height: 250px; }
.evidence-step { color: #2563eb; font-size: 12px; font-weight: 800; letter-spacing: .04em; }
.source-card h3 { margin: 12px 0 8px; color: #0f172a; font-size: 17px; line-height: 1.45; }
.source-card p { flex: 1; margin: 0; color: #64748b; font-size: 13px; line-height: 1.75; }
.evidence-tags { display: flex; gap: 7px; margin: 14px 0; }
.source-card a { color: #2563eb; font-size: 13px; font-weight: 700; }
.boundary-card { border-top: 3px solid #f59e0b; }
.audit-list { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.audit-list > div { padding: 14px; border: 1px solid #e2e8f0; border-radius: 9px; background: #f8fafc; }
.audit-list strong, .audit-list span { display: block; }
.audit-list strong { color: #0f172a; }
.audit-list span { margin-top: 7px; color: #64748b; font-size: 13px; line-height: 1.6; }
@media (max-width: 1050px) {
  .factor-hero, .evidence-grid, .audit-list { grid-template-columns: 1fr; }
}
</style>
