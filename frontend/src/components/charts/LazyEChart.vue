<template>
  <component
    :is="AsyncEChartCore"
    :option="option"
    :autoresize="autoresize"
    :style="style"
    :theme="theme"
    :init-options="initOptions"
  />
</template>

<script setup>
import { defineAsyncComponent } from 'vue'
import ChartLoadingPlaceholder from '@/components/charts/ChartLoadingPlaceholder.vue'

const AsyncEChartCore = defineAsyncComponent({
  loader: () => import('@/components/charts/EChartCore.vue'),
  loadingComponent: ChartLoadingPlaceholder,
  delay: 120,
  timeout: 15000
})

defineProps({
  option: {
    type: Object,
    required: true
  },
  autoresize: {
    type: Boolean,
    default: true
  },
  style: {
    type: [Object, String],
    default: null
  },
  theme: {
    type: [String, Object],
    default: null
  },
  initOptions: {
    type: Object,
    default: null
  }
})
</script>
