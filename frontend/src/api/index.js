import axios from 'axios'

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000',
  timeout: 10000
})

export async function getDataset() {
  const res = await http.get('/api/dataset')
  return res.data.data
}

export async function getOverview() {
  const res = await http.get('/api/overview')
  return res.data.data
}

export async function getBuildings() {
  const res = await http.get('/api/buildings')
  return res.data.data
}

export async function getBuilding(id) {
  const res = await http.get(`/api/buildings/${id}`)
  return res.data.data
}

export async function getBuildingTimeseries(id) {
  const res = await http.get(`/api/buildings/${id}/timeseries`)
  return res.data.data
}

export async function getPrediction(id) {
  const res = await http.get(`/api/buildings/${id}/predict?horizon=24`)
  return res.data.data
}

export async function getAnomalies() {
  const res = await http.get('/api/anomalies')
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

export async function getWeeklyReport() {
  const res = await http.get('/api/report/weekly')
  return res.data.data
}
