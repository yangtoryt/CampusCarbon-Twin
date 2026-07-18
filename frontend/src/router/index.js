import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/dashboard' },
  { path: '/dashboard', component: () => import('../views/Dashboard.vue') },
  { path: '/buildings', component: () => import('../views/Buildings.vue') },
  { path: '/building/:id', component: () => import('../views/BuildingDetail.vue') },
  { path: '/efficiency', component: () => import('../views/EfficiencyBenchmark.vue') },
  { path: '/heatmap', component: () => import('../views/LoadHeatmap.vue') },
  { path: '/prediction', component: () => import('../views/Prediction.vue') },
  { path: '/anomalies', component: () => import('../views/Anomalies.vue') },
  { path: '/scenario', component: () => import('../views/Scenario.vue') },
  { path: '/report', component: () => import('../views/Report.vue') }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
