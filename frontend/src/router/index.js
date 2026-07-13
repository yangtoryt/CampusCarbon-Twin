import { createRouter, createWebHistory } from 'vue-router'

import Dashboard from '../views/Dashboard.vue'
import Buildings from '../views/Buildings.vue'
import BuildingDetail from '../views/BuildingDetail.vue'
import Prediction from '../views/Prediction.vue'
import Anomalies from '../views/Anomalies.vue'
import Scenario from '../views/Scenario.vue'
import Report from '../views/Report.vue'

const routes = [
  { path: '/', redirect: '/dashboard' },
  { path: '/dashboard', component: Dashboard },
  { path: '/buildings', component: Buildings },
  { path: '/building/:id', component: BuildingDetail },
  { path: '/prediction', component: Prediction },
  { path: '/anomalies', component: Anomalies },
  { path: '/scenario', component: Scenario },
  { path: '/report', component: Report }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
