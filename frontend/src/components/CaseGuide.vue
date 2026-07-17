<template>
  <section class="case-guide" aria-label="案例分析进度">
    <div class="case-guide__summary">
      <el-tag type="warning" effect="dark">案例分析</el-tag>
      <div>
        <strong>{{ CASE_STUDY.title }}</strong>
        <span>{{ CASE_STUDY.date }} · {{ CASE_STUDY.buildingName }} · 参数化情景估算</span>
      </div>
    </div>

    <div class="case-guide__steps">
      <button
        v-for="(step, index) in CASE_STUDY.steps"
        :key="step.key"
        type="button"
        class="case-guide__step"
        :class="{ active: index === activeIndex, complete: index < activeIndex }"
        @click="goStep(step.key)"
      >
        <span>{{ index + 1 }}</span>{{ step.label }}
      </button>
    </div>

    <div class="case-guide__actions">
      <el-button size="small" :disabled="activeIndex === 0" @click="goOffset(-1)">上一步</el-button>
      <el-button
        v-if="activeIndex < CASE_STUDY.steps.length - 1"
        size="small"
        type="primary"
        @click="goOffset(1)"
      >
        下一步
      </el-button>
      <el-button size="small" text @click="exitCase">退出分析</el-button>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { buildCaseRoute, CASE_STUDY, currentCaseStepIndex } from '../config/caseStudy'

const route = useRoute()
const router = useRouter()
const activeIndex = computed(() => currentCaseStepIndex(route))

function goStep(stepKey) {
  router.push(buildCaseRoute(stepKey))
}

function goOffset(offset) {
  const target = CASE_STUDY.steps[activeIndex.value + offset]
  if (target) goStep(target.key)
}

function exitCase() {
  const query = { ...route.query }
  delete query.case
  router.push({ path: route.path, query })
}
</script>

<style scoped>
.case-guide {
  display: grid;
  grid-template-columns: minmax(250px, 0.9fr) minmax(420px, 1.4fr) auto;
  align-items: center;
  gap: 18px;
  padding: 10px 18px;
  background: #fffbeb;
  border-bottom: 1px solid #fde68a;
}

.case-guide__summary {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #78350f;
}

.case-guide__summary strong,
.case-guide__summary span {
  display: block;
}

.case-guide__summary span {
  margin-top: 2px;
  color: #92400e;
  font-size: 12px;
}

.case-guide__steps {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.case-guide__step {
  border: 0;
  background: transparent;
  color: #92400e;
  cursor: pointer;
  font: inherit;
  font-size: 12px;
  padding: 5px 7px;
  border-radius: 999px;
  white-space: nowrap;
}

.case-guide__step span {
  display: inline-grid;
  place-items: center;
  width: 20px;
  height: 20px;
  margin-right: 5px;
  border: 1px solid #f59e0b;
  border-radius: 50%;
  font-weight: 700;
}

.case-guide__step.complete,
.case-guide__step.active {
  color: #ffffff;
  background: #d97706;
}

.case-guide__step.complete span,
.case-guide__step.active span {
  border-color: #ffffff;
}

.case-guide__actions {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
}

@media (max-width: 1180px) {
  .case-guide {
    grid-template-columns: 1fr;
  }
  .case-guide__steps {
    justify-content: flex-start;
    overflow-x: auto;
  }
  .case-guide__actions {
    justify-content: flex-start;
  }
}
</style>
