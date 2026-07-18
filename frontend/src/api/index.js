import axios from 'axios'

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000',
  timeout: 10000
})

export async function getDataset() {
  const res = await http.get('/api/dataset')
  return res.data.data
}

export async function getOverview(date) {
  const res = await http.get('/api/overview', { params: date ? { date } : {} })
  return res.data.data
}

export async function getBuildings(date) {
  const res = await http.get('/api/buildings', { params: date ? { date } : {} })
  return res.data.data
}

export async function getBuilding(id, date) {
  const res = await http.get(`/api/buildings/${id}`, { params: date ? { date } : {} })
  return res.data.data
}

export async function getBuildingTimeseries(id, params = {}) {
  const res = await http.get(`/api/buildings/${id}/timeseries`, { params })
  return res.data.data
}

export async function getLoadHeatmap(date) {
  const res = await http.get('/api/analytics/load-heatmap', { params: date ? { date } : {} })
  return res.data.data
}

export async function getEfficiencyBenchmark() {
  const res = await http.get('/api/analytics/efficiency')
  return res.data.data
}

export async function getCarbonLedger(params = {}) {
  const res = await http.get('/api/carbon/ledger', { params })
  return res.data.data
}

export async function getEmissionFactors() {
  const res = await http.get('/api/carbon/factors')
  return res.data.data
}

export async function getPrediction(id) {
  const res = await http.get(`/api/buildings/${id}/predict?horizon=24`)
  return res.data.data
}

export async function getAnomalies(params = {}) {
  const res = await http.get('/api/anomalies', { params })
  return res.data.data
}

export async function getAlertStatistics(params = {}) {
  const res = await http.get('/api/alerts/statistics', { params })
  return res.data.data
}

export async function getScenarios() {
  const res = await http.get('/api/scenarios')
  return res.data.data
}

export async function runScenario(payload) {
  const res = await http.post('/api/scenario/run', payload)
  return res.data.data
}

export async function compareScenarios(payloads) {
  if (!Array.isArray(payloads) || payloads.length < 1 || payloads.length > 3) {
    throw new Error('策略比较必须包含 1—3 个同口径情景。')
  }
  return Promise.all(payloads.map(payload => runScenario(payload)))
}

export async function runCarbonTarget(payload) {
  const res = await http.post('/api/carbon/targets/run', payload)
  return res.data.data
}

export async function getWeeklyReport() {
  const res = await http.get('/api/report/weekly')
  return res.data.data
}
