export const CASE_STUDY = Object.freeze({
  id: 'iblend-dining-20171012',
  title: '餐饮楼低占用高用电案例',
  date: '2017-10-12',
  buildingId: 'B005',
  buildingName: '餐饮楼',
  scenarioId: 'S003',
  scenarioName: '餐饮楼非用餐时段待机优化',
  dayStart: '2017-10-12T00:00:00',
  dayEnd: '2017-10-13T00:00:00',
  startTime: '2017-10-12T03:00:00',
  endTime: '2017-10-12T10:00:00',
  reductionRate: 0.1,
  anomalyCount: 2,
  selectionReason: '该数据日源数据覆盖完整，并包含两类可复核的餐饮楼异常。',
  steps: [
    { key: 'overview', label: '校园总览', path: '/dashboard' },
    { key: 'anomalies', label: '异常证据', path: '/anomalies' },
    { key: 'building', label: '楼栋分析', path: '/building/B005' },
    { key: 'scenario', label: '策略比较', path: '/scenario' },
    { key: 'report', label: '结果报告', path: '/report' }
  ]
})

export function isCaseStudyActive(route) {
  return route.query.case === CASE_STUDY.id
}

export function buildCaseRoute(stepKey) {
  const step = CASE_STUDY.steps.find(item => item.key === stepKey)
  if (!step) throw new Error(`Unknown case-study step: ${stepKey}`)
  return { path: step.path, query: { case: CASE_STUDY.id } }
}

export function currentCaseStepIndex(route) {
  const index = CASE_STUDY.steps.findIndex(step => step.path === route.path)
  return index >= 0 ? index : 0
}
