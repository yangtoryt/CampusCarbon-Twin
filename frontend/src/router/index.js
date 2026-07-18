import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/dashboard' },
  { path: '/dashboard', component: () => import('../views/Dashboard.vue') },
  { path: '/buildings', component: () => import('../views/Buildings.vue') },
  { path: '/building/:id', component: () => import('../views/BuildingDetail.vue') },
  { path: '/efficiency', component: () => import('../views/EfficiencyBenchmark.vue') },
  { path: '/heatmap', component: () => import('../views/LoadHeatmap.vue') },
  { path: '/carbon-ledger', component: () => import('../views/CarbonLedger.vue') },
  { path: '/emission-factors', component: () => import('../views/EmissionFactors.vue') },
  { path: '/prediction', component: () => import('../views/Prediction.vue') },
  { path: '/anomalies', component: () => import('../views/Anomalies.vue') },
  { path: '/alert-statistics', component: () => import('../views/AlertStatistics.vue') },
  { path: '/scenario', component: () => import('../views/Scenario.vue') },
  { path: '/carbon-targets', component: () => import('../views/CarbonTargets.vue') },
  { path: '/report', component: () => import('../views/Report.vue') }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
