<template>
  <v-chart
    :option="option"
    :autoresize="autoresize"
    :style="style"
    :theme="theme"
    :init-options="initOptions"
  />
</template>

<script setup>
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart, ScatterChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TitleComponent, TooltipComponent } from 'echarts/components'
import VChart from 'vue-echarts'

use([
  CanvasRenderer,
  LineChart,
  PieChart,
  BarChart,
  ScatterChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent
])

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
