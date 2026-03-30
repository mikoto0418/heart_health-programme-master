<template>
  <MainLayout>
    <div class="admin-page app-page">
      <div class="page-shell dashboard-shell">
        <section class="glass-panel hero-panel">
          <div class="hero-content">
            <h2>管理中心洞察面板</h2>
            <p>仅展示统计指标与风险趋势，不显示任何聊天正文。</p>
          </div>
          <div class="hero-actions">
            <el-select v-model="days" style="width: 140px" @change="handleDaysChange">
              <el-option label="最近 7 天" :value="7" />
              <el-option label="最近 30 天" :value="30" />
              <el-option label="最近 90 天" :value="90" />
            </el-select>
            <el-switch
              v-model="isRealtimeMode"
              inline-prompt
              active-text="实时"
              inactive-text="手动"
              @change="handleRefreshModeChange"
            />
            <el-tag :type="isRealtimeMode ? 'success' : 'info'">
              {{
                isRealtimeMode
                  ? `实时刷新（每 ${REALTIME_REFRESH_INTERVAL_SECONDS} 秒）`
                  : `手动刷新（每 ${MANUAL_STATUS_CHECK_INTERVAL_SECONDS} 秒检测新数据）`
              }}
            </el-tag>
            <el-button type="primary" :loading="refreshing" @click="refreshAll()">立即刷新</el-button>
            <el-button :loading="loadingOverview" @click="loadOverview">仅刷新总览</el-button>
          </div>
        </section>

        <section class="metric-grid">
          <article class="data-card metric-card">
            <span>学生总数</span>
            <strong>{{ cards.total_students ?? 0 }}</strong>
          </article>
          <article class="data-card metric-card">
            <span>活跃学生</span>
            <strong>{{ cards.active_students ?? 0 }}</strong>
          </article>
          <article class="data-card metric-card">
            <span>用户消息总量</span>
            <strong>{{ cards.total_user_messages ?? 0 }}</strong>
          </article>
          <article class="data-card metric-card warn">
            <span>高风险消息</span>
            <strong>{{ cards.high_risk_messages ?? 0 }}</strong>
          </article>
          <article class="data-card metric-card danger">
            <span>待处理预警</span>
            <strong>{{ cards.pending_emergencies ?? 0 }}</strong>
          </article>
        </section>

        <section class="trend-strip glass-panel">
          <div class="trend-item">
            <span>趋势结论</span>
            <el-tag :type="trendTagType">{{ trendLabel }}</el-tag>
          </div>
          <div class="trend-item">
            <span>最近均值</span>
            <strong>{{ formatScore(trendSummary.recent_avg) }}</strong>
          </div>
          <div class="trend-item">
            <span>上一周期均值</span>
            <strong>{{ formatScore(trendSummary.previous_avg) }}</strong>
          </div>
          <div class="trend-item">
            <span>变化量</span>
            <strong>{{ formatScore(trendSummary.delta) }}</strong>
          </div>
          <div class="trend-item">
            <span>快照时间</span>
            <strong>{{ formatDateTime(generatedAt) }}</strong>
          </div>
        </section>

        <section class="glass-panel chart-section">
          <div class="section-header">
            <h3>系统趋势洞察</h3>
          </div>
          <el-row :gutter="12">
            <el-col :xs="24" :md="12">
              <el-card>
                <template #header>消息量趋势</template>
                <LazyEChart class="chart" :option="messageTrendOption" :autoresize="true" />
              </el-card>
            </el-col>
            <el-col :xs="24" :md="12">
              <el-card>
                <template #header>平均情绪趋势</template>
                <LazyEChart class="chart" :option="emotionTrendOption" :autoresize="true" />
              </el-card>
            </el-col>
            <el-col :xs="24" :md="8">
              <el-card>
                <template #header>风险等级分布</template>
                <LazyEChart class="chart" :option="riskDistributionOption" :autoresize="true" />
              </el-card>
            </el-col>
            <el-col :xs="24" :md="16">
              <el-card>
                <template #header>日度情绪构成</template>
                <LazyEChart class="chart" :option="dailyEmotionMixOption" :autoresize="true" />
              </el-card>
            </el-col>
            <el-col :xs="24" :md="12">
              <el-card>
                <template #header>预警处置效率</template>
                <LazyEChart class="chart" :option="emergencyEfficiencyOption" :autoresize="true" />
              </el-card>
            </el-col>
            <el-col :xs="24" :md="12">
              <el-card>
                <template #header>风险用户 Top10</template>
                <LazyEChart class="chart" :option="rankingOption" :autoresize="true" />
              </el-card>
            </el-col>
            <el-col :xs="24" :md="24">
              <el-card>
                <template #header>活跃度与情绪关系</template>
                <LazyEChart class="chart" :option="scatterOption" :autoresize="true" />
              </el-card>
            </el-col>
          </el-row>
        </section>

        <section class="glass-panel table-section">
          <div class="section-header">
            <h3>用户情绪洞察</h3>
            <el-button :loading="loadingUsers" @click="loadInsightUsers">刷新列表</el-button>
          </div>
          <div class="table-scroll">
            <el-table
              :data="insightUsers"
              stripe
              border
              @row-click="handleSelectUser"
              :row-class-name="userRowClassName"
            >
              <el-table-column prop="student_id" label="学号" min-width="120" />
              <el-table-column prop="username" label="用户名" min-width="120" />
              <el-table-column prop="message_count" label="消息数" min-width="90" />
              <el-table-column label="平均情绪分" min-width="120">
                <template #default="{ row }">{{ formatScore(row.avg_emotion_score) }}</template>
              </el-table-column>
              <el-table-column label="平均风险分" min-width="120">
                <template #default="{ row }">{{ formatScore(row.avg_risk_score) }}</template>
              </el-table-column>
              <el-table-column label="高风险占比" min-width="120">
                <template #default="{ row }">{{ formatRatio(row.high_risk_ratio) }}</template>
              </el-table-column>
              <el-table-column label="消极占比" min-width="120">
                <template #default="{ row }">{{ formatRatio(row.negative_ratio) }}</template>
              </el-table-column>
              <el-table-column label="消极消息数" min-width="110">
                <template #default="{ row }">{{ row.emotion_count?.negative ?? 0 }}</template>
              </el-table-column>
              <el-table-column label="最后消息时间" min-width="180">
                <template #default="{ row }">{{ formatDateTime(row.last_message_at) }}</template>
              </el-table-column>
            </el-table>
          </div>

          <div class="pager-wrap">
            <el-pagination
              background
              layout="total, prev, pager, next"
              :total="usersPagination.total"
              :page-size="usersPagination.perPage"
              :current-page="usersPagination.page"
              @current-change="handleUsersPageChange"
            />
          </div>

          <el-card v-if="selectedUserDetail" class="drilldown-card">
            <template #header>
              <span>
                单用户趋势（{{ selectedUserDetail.user?.username }} / {{ selectedUserDetail.user?.student_id }}）
              </span>
            </template>
            <div class="drilldown-summary">
              <el-tag>消息数：{{ selectedUserDetail.summary?.message_count ?? 0 }}</el-tag>
              <el-tag type="success">平均情绪分：{{ formatScore(selectedUserDetail.summary?.avg_emotion_score) }}</el-tag>
              <el-tag type="warning">平均风险分：{{ formatScore(selectedUserDetail.summary?.avg_risk_score) }}</el-tag>
            </div>
            <LazyEChart class="chart" :option="userTrendOption" :autoresize="true" />
          </el-card>
        </section>

        <section class="glass-panel table-section">
          <div class="section-header">
            <h3>紧急预警处理</h3>
            <div class="toolbar">
              <el-select v-model="emergencyStatus" style="width: 140px" @change="loadEmergencies">
                <el-option label="全部" value="" />
                <el-option label="待处理" value="pending" />
                <el-option label="已处理" value="resolved" />
              </el-select>
              <el-button :loading="loadingEmergencies" @click="loadEmergencies">刷新</el-button>
            </div>
          </div>

          <div class="table-scroll">
            <el-table :data="emergencies" stripe>
              <el-table-column prop="id" label="ID" width="80" />
              <el-table-column prop="username" label="用户" min-width="120" />
              <el-table-column prop="status" label="状态" min-width="100">
                <template #default="{ row }">{{ formatEmergencyStatus(row.status) }}</template>
              </el-table-column>
              <el-table-column prop="triggered_at" label="触发时间" min-width="180">
                <template #default="{ row }">{{ formatDateTime(row.triggered_at) }}</template>
              </el-table-column>
              <el-table-column prop="resolved_at" label="处理时间" min-width="180">
                <template #default="{ row }">{{ formatDateTime(row.resolved_at) }}</template>
              </el-table-column>
              <el-table-column prop="handled_by" label="处理人" min-width="120" />
              <el-table-column label="备注" min-width="220">
                <template #default="{ row }">{{ formatEmergencyNote(row.notes) }}</template>
              </el-table-column>
              <el-table-column label="操作" width="120" fixed="right">
                <template #default="{ row }">
                  <el-button
                    type="primary"
                    link
                    :disabled="row.status === 'resolved'"
                    @click="handleResolveEmergency(row)"
                  >
                    标记处理
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </section>
      </div>
    </div>
  </MainLayout>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import MainLayout from '@/components/layout/MainLayout.vue'
import LazyEChart from '@/components/charts/LazyEChart.vue'
import { useAuthStore } from '@/stores/auth'
import {
  getEmergencies,
  getInsightUserDetail,
  getInsightsOverview,
  getInsightsStatus,
  getInsightsUsers,
  refreshInsights,
  resolveEmergency
} from '@/api/admin'

const authStore = useAuthStore()

const REALTIME_REFRESH_INTERVAL_MS = 30000
const MANUAL_STATUS_CHECK_INTERVAL_MS = 20000
const REALTIME_REFRESH_INTERVAL_SECONDS = REALTIME_REFRESH_INTERVAL_MS / 1000
const MANUAL_STATUS_CHECK_INTERVAL_SECONDS = MANUAL_STATUS_CHECK_INTERVAL_MS / 1000
const REFRESH_MODE_STORAGE_KEY = 'admin_insights_refresh_mode'

const days = ref(30)
const generatedAt = ref('')
const loadingOverview = ref(false)
const loadingUsers = ref(false)
const loadingUserDetail = ref(false)
const loadingEmergencies = ref(false)
const refreshing = ref(false)
const statusChecking = ref(false)
const isRealtimeMode = ref(false)
const hasPendingRefreshPrompt = ref(false)
const lastPromptedMessageAt = ref('')

const realtimeTimer = ref(null)
const manualStatusTimer = ref(null)

const insightOverview = ref({
  cards: {},
  trend_summary: {},
  charts: {
    message_trend: { dates: [], counts: [] },
    avg_emotion_trend: { dates: [], scores: [] },
    risk_distribution: [],
    daily_emotion_mix: [],
    emergency_efficiency: {
      status: { pending: 0, resolved: 0 },
      dates: [],
      resolved_counts: [],
      avg_handle_hours: []
    },
    user_risk_ranking: [],
    activity_emotion_scatter: []
  }
})

const insightUsers = ref([])
const usersPagination = reactive({
  page: 1,
  perPage: 20,
  total: 0
})

const selectedUserId = ref(null)
const selectedUserDetail = ref(null)

const emergencies = ref([])
const emergencyStatus = ref('pending')

const cards = computed(() => insightOverview.value.cards || {})
const trendSummary = computed(() => insightOverview.value.trend_summary || {})
const charts = computed(() => insightOverview.value.charts || {})

const trendLabel = computed(() => {
  const map = {
    improving: '改善',
    stable: '稳定',
    declining: '下降'
  }
  return map[trendSummary.value.label] || '稳定'
})

const trendTagType = computed(() => {
  const label = trendSummary.value.label
  if (label === 'improving') return 'success'
  if (label === 'declining') return 'danger'
  return 'info'
})

const messageTrendOption = computed(() => {
  const data = charts.value.message_trend || { dates: [], counts: [] }
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: data.dates || [] },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      {
        name: '消息数',
        type: 'line',
        smooth: true,
        data: data.counts || [],
        itemStyle: { color: '#0f766e' },
        areaStyle: { color: 'rgba(15, 118, 110, 0.16)' }
      }
    ]
  }
})

const emotionTrendOption = computed(() => {
  const data = charts.value.avg_emotion_trend || { dates: [], scores: [] }
  return {
    tooltip: {
      trigger: 'axis',
      valueFormatter: (value) => (value == null ? '-' : Number(value).toFixed(3))
    },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: data.dates || [] },
    yAxis: { type: 'value', min: 0, max: 1 },
    series: [
      {
        name: '平均情绪分',
        type: 'line',
        smooth: true,
        connectNulls: false,
        data: data.scores || [],
        itemStyle: { color: '#2563eb' },
        areaStyle: { color: 'rgba(37, 99, 235, 0.16)' }
      }
    ]
  }
})

const riskDistributionOption = computed(() => {
  const dist = charts.value.risk_distribution || []
  const labelMap = { low: '低风险', medium: '中风险', high: '高风险' }
  const colorMap = { low: '#16a34a', medium: '#f59e0b', high: '#ef4444' }

  return {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [
      {
        type: 'pie',
        radius: ['45%', '70%'],
        data: dist.map((item) => ({
          name: labelMap[item.name] || item.name,
          value: item.value,
          itemStyle: { color: colorMap[item.name] || '#94a3b8' }
        }))
      }
    ]
  }
})

const dailyEmotionMixOption = computed(() => {
  const data = charts.value.daily_emotion_mix || []
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['积极', '中性', '消极'] },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: data.map((item) => item.date) },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      {
        name: '积极',
        type: 'bar',
        stack: 'emotion',
        itemStyle: { color: '#16a34a' },
        data: data.map((item) => item.positive)
      },
      {
        name: '中性',
        type: 'bar',
        stack: 'emotion',
        itemStyle: { color: '#2563eb' },
        data: data.map((item) => item.neutral)
      },
      {
        name: '消极',
        type: 'bar',
        stack: 'emotion',
        itemStyle: { color: '#f97316' },
        data: data.map((item) => item.negative)
      }
    ]
  }
})

const emergencyEfficiencyOption = computed(() => {
  const data = charts.value.emergency_efficiency || {
    dates: [],
    resolved_counts: [],
    avg_handle_hours: [],
    status: { pending: 0, resolved: 0 }
  }

  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['当日处理数', '平均处理时长(h)'] },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: data.dates || [] },
    yAxis: [
      { type: 'value', name: '处理数', minInterval: 1 },
      { type: 'value', name: '小时' }
    ],
    series: [
      {
        name: '当日处理数',
        type: 'bar',
        itemStyle: { color: '#0f766e' },
        data: data.resolved_counts || []
      },
      {
        name: '平均处理时长(h)',
        type: 'line',
        yAxisIndex: 1,
        smooth: true,
        itemStyle: { color: '#ef4444' },
        data: data.avg_handle_hours || []
      }
    ]
  }
})

const rankingOption = computed(() => {
  const ranking = charts.value.user_risk_ranking || []
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'value', max: 100 },
    yAxis: { type: 'category', data: ranking.map((item) => item.username) },
    series: [
      {
        type: 'bar',
        itemStyle: { color: '#ef4444' },
        data: ranking.map((item) => item.avg_risk_score)
      }
    ]
  }
})

const scatterOption = computed(() => {
  const points = charts.value.activity_emotion_scatter || []
  const data = points.map((item) => ({
    ...item,
    value: [Number(item.message_count || 0), Number(item.avg_emotion_score || 0), Number(item.avg_risk_score || 0)]
  }))

  return {
    tooltip: {
      formatter: (params) => {
        const item = params.data || {}
        return `${item.username}<br/>消息数：${item.message_count}<br/>平均情绪分：${formatScore(
          item.avg_emotion_score
        )}<br/>平均风险分：${formatScore(item.avg_risk_score)}`
      }
    },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'value', name: '消息数' },
    yAxis: { type: 'value', min: 0, max: 1, name: '平均情绪分' },
    series: [
      {
        type: 'scatter',
        symbolSize: (value) => {
          const risk = Number(value?.[2] ?? 0)
          return Math.max(10, Math.min(36, 10 + risk / 4))
        },
        itemStyle: { color: '#0f766e', opacity: 0.78 },
        data
      }
    ]
  }
})

const userTrendOption = computed(() => {
  const trend = selectedUserDetail.value?.daily_trend || []
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: trend.map((item) => item.date) },
    yAxis: { type: 'value', min: 0, max: 1 },
    series: [
      {
        name: '平均情绪分',
        type: 'line',
        smooth: true,
        itemStyle: { color: '#2563eb' },
        data: trend.map((item) => item.avg_emotion_score)
      }
    ]
  }
})

const getErrorMessage = (error, fallback) => error?.response?.data?.error || error?.message || fallback

const formatScore = (value) => {
  if (value == null || value === '') return '-'
  return Number(value).toFixed(3)
}

const formatRatio = (value) => {
  if (value == null) return '-'
  return `${(Number(value) * 100).toFixed(1)}%`
}

const formatDateTime = (value) => {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)

  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  const hh = String(date.getHours()).padStart(2, '0')
  const mm = String(date.getMinutes()).padStart(2, '0')
  const ss = String(date.getSeconds()).padStart(2, '0')
  return `${y}-${m}-${d} ${hh}:${mm}:${ss}`
}

const formatEmergencyStatus = (status) => {
  const map = {
    pending: '待处理',
    resolved: '已处理'
  }
  return map[status] || status || '-'
}

const formatEmergencyNote = (note) => {
  if (note == null || note === '') return '-'
  const text = String(note).trim()
  if (!text) return '-'

  if (text === 'No emergency contact configured; record persisted.') {
    return '未配置紧急联系人，系统已记录事件待人工跟进。'
  }

  const notifiedMatch = text.match(/^contact_notified=(true|false|True|False);\s*phone=(.+)$/)
  if (notifiedMatch) {
    const notified = notifiedMatch[1].toLowerCase() === 'true'
    const phone = notifiedMatch[2]
    return `紧急联系人通知${notified ? '成功' : '失败'}；联系电话：${phone}`
  }

  return text
}

const userRowClassName = ({ row }) => (row.user_id === selectedUserId.value ? 'selected-user-row' : '')

const readStoredRefreshMode = () => {
  if (typeof window === 'undefined') return false
  return window.localStorage.getItem(REFRESH_MODE_STORAGE_KEY) === 'realtime'
}

const persistRefreshMode = (isRealtime) => {
  if (typeof window === 'undefined') return
  window.localStorage.setItem(REFRESH_MODE_STORAGE_KEY, isRealtime ? 'realtime' : 'manual')
}

const isBusy = () =>
  refreshing.value || loadingOverview.value || loadingUsers.value || loadingUserDetail.value || loadingEmergencies.value

const clearRefreshTimers = () => {
  if (realtimeTimer.value) {
    window.clearInterval(realtimeTimer.value)
    realtimeTimer.value = null
  }
  if (manualStatusTimer.value) {
    window.clearInterval(manualStatusTimer.value)
    manualStatusTimer.value = null
  }
}

const syncInsightsStatus = async ({ promptOnNewData = false, silent = false } = {}) => {
  if (statusChecking.value) return null

  statusChecking.value = true
  try {
    const data = await getInsightsStatus({ days: days.value })

    if (!promptOnNewData || isRealtimeMode.value) {
      return data
    }

    const latestMessageAt = data?.latest_student_message_at
    if (!data?.has_new_data || !latestMessageAt) {
      return data
    }

    if (hasPendingRefreshPrompt.value || lastPromptedMessageAt.value === latestMessageAt) {
      return data
    }

    hasPendingRefreshPrompt.value = true
    try {
      await ElMessageBox.confirm(
        `上次快照：${formatDateTime(data.generated_at)}\n检测到学生账号出现新数据（最新消息：${formatDateTime(
          latestMessageAt
        )}），是否立即刷新？`,
        '发现新数据',
        {
          type: 'warning',
          confirmButtonText: '立即刷新',
          cancelButtonText: '稍后',
          closeOnClickModal: false
        }
      )
      await refreshAll({ silentSuccess: true })
      ElMessage.success('洞察快照已更新到最新数据')
    } catch (error) {
      if (!['cancel', 'close'].includes(error) && !silent) {
        ElMessage.error(getErrorMessage(error, '刷新确认失败'))
      }
    } finally {
      lastPromptedMessageAt.value = latestMessageAt
      hasPendingRefreshPrompt.value = false
    }

    return data
  } catch (error) {
    if (!silent) {
      ElMessage.error(getErrorMessage(error, '检测洞察状态失败'))
    }
    return null
  } finally {
    statusChecking.value = false
  }
}

const setupRefreshModeTimers = () => {
  clearRefreshTimers()

  if (isRealtimeMode.value) {
    realtimeTimer.value = window.setInterval(() => {
      if (isBusy()) return
      refreshAll({ silentSuccess: true, silentError: true }).catch(() => {})
    }, REALTIME_REFRESH_INTERVAL_MS)
    return
  }

  manualStatusTimer.value = window.setInterval(() => {
    if (isBusy() || hasPendingRefreshPrompt.value) return
    syncInsightsStatus({ promptOnNewData: true, silent: true }).catch(() => {})
  }, MANUAL_STATUS_CHECK_INTERVAL_MS)
}

const loadOverview = async () => {
  loadingOverview.value = true
  try {
    const data = await getInsightsOverview({ days: days.value })
    insightOverview.value = data?.overview || insightOverview.value
    generatedAt.value = data?.generated_at || ''
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载洞察总览失败'))
  } finally {
    loadingOverview.value = false
  }
}

const loadInsightUsers = async () => {
  loadingUsers.value = true
  try {
    const data = await getInsightsUsers({
      days: days.value,
      page: usersPagination.page,
      per_page: usersPagination.perPage
    })
    insightUsers.value = data?.users || []
    usersPagination.total = Number(data?.total || 0)
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载用户洞察失败'))
  } finally {
    loadingUsers.value = false
  }
}

const loadUserDetail = async (userId) => {
  if (!userId) return
  loadingUserDetail.value = true
  try {
    const data = await getInsightUserDetail(userId, { days: days.value })
    selectedUserDetail.value = data
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载用户趋势失败'))
  } finally {
    loadingUserDetail.value = false
  }
}

const loadEmergencies = async () => {
  loadingEmergencies.value = true
  try {
    const params = {}
    if (emergencyStatus.value) params.status = emergencyStatus.value
    const data = await getEmergencies(params)
    emergencies.value = data?.emergencies || []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载紧急记录失败'))
  } finally {
    loadingEmergencies.value = false
  }
}

const refreshAll = async ({ silentSuccess = false, silentError = false } = {}) => {
  if (refreshing.value) return

  refreshing.value = true
  try {
    await refreshInsights({ days: days.value })
    await Promise.all([loadOverview(), loadInsightUsers(), loadEmergencies()])
    if (selectedUserId.value) {
      await loadUserDetail(selectedUserId.value)
    }
    if (!silentSuccess) {
      ElMessage.success('洞察快照已刷新')
    }
  } catch (error) {
    if (!silentError) {
      ElMessage.error(getErrorMessage(error, '刷新失败'))
    }
  } finally {
    refreshing.value = false
  }
}

const handleRefreshModeChange = async (value) => {
  persistRefreshMode(value)
  setupRefreshModeTimers()

  if (value) {
    ElMessage.success(`已切换为实时刷新（每 ${REALTIME_REFRESH_INTERVAL_SECONDS} 秒）`)
    await refreshAll({ silentSuccess: true })
    return
  }

  ElMessage.info(`已切换为手动刷新（每 ${MANUAL_STATUS_CHECK_INTERVAL_SECONDS} 秒检测新数据）`)
  await syncInsightsStatus({ promptOnNewData: false, silent: true })
}

const handleSelectUser = async (row) => {
  selectedUserId.value = row.user_id
  await loadUserDetail(row.user_id)
}

const handleUsersPageChange = async (page) => {
  usersPagination.page = page
  await loadInsightUsers()
}

const handleResolveEmergency = async (row) => {
  try {
    const presetNote = formatEmergencyNote(row.notes)
    const { value } = await ElMessageBox.prompt('请输入处理备注', '处理紧急记录', {
      confirmButtonText: '确认处理',
      cancelButtonText: '取消',
      inputPlaceholder: '例如：已电话联系并跟进',
      inputValue: presetNote === '-' ? '' : presetNote
    })

    await resolveEmergency(row.id, {
      handler: authStore.userInfo?.username || '系统管理员',
      notes: value || ''
    })

    ElMessage.success('紧急记录已处理')
    await Promise.all([loadEmergencies(), loadOverview()])
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') {
      ElMessage.error(getErrorMessage(error, '处理失败'))
    }
  }
}

const handleDaysChange = async () => {
  usersPagination.page = 1
  selectedUserId.value = null
  selectedUserDetail.value = null
  lastPromptedMessageAt.value = ''
  await refreshAll()
  if (!isRealtimeMode.value) {
    await syncInsightsStatus({ promptOnNewData: false, silent: true })
  }
}

onMounted(async () => {
  isRealtimeMode.value = readStoredRefreshMode()
  await refreshAll({ silentSuccess: true })
  setupRefreshModeTimers()
  if (!isRealtimeMode.value) {
    await syncInsightsStatus({ promptOnNewData: false, silent: true })
  }
})

onBeforeUnmount(() => {
  clearRefreshTimers()
})
</script>

<style scoped lang="scss">
.admin-page {
  height: 100%;
  overflow-y: auto;
}

.dashboard-shell {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.hero-panel {
  padding: 16px;
  display: flex;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.hero-content h2 {
  margin: 0;
  font-size: 30px;
  color: var(--text-primary);
}

.hero-content p {
  margin: 8px 0 0;
  color: var(--text-light);
}

.hero-actions {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
}

.metric-card {
  padding: 14px;
}

.metric-card span {
  color: var(--text-light);
  font-size: 13px;
}

.metric-card strong {
  margin-top: 8px;
  display: block;
  font-size: 30px;
  line-height: 1;
  color: var(--text-primary);
}

.metric-card.warn {
  background: linear-gradient(165deg, #fffaf1, #fff);
  border-color: #f4d4a1;
}

.metric-card.danger {
  background: linear-gradient(165deg, #fff5f5, #fff);
  border-color: #f3b9b9;
}

.trend-strip {
  padding: 12px 14px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.trend-item {
  border-radius: 10px;
  border: 1px solid var(--border-color);
  background: #fff;
  padding: 8px 10px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: var(--text-secondary);
}

.trend-item strong {
  color: var(--text-primary);
}

.chart-section,
.table-section {
  padding: 12px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.section-header h3 {
  margin: 0;
  font-size: 20px;
  color: var(--text-primary);
}

.chart {
  height: 320px;
}

.toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
}

.table-scroll {
  width: 100%;
  overflow-x: auto;
}

.table-scroll::-webkit-scrollbar {
  height: 8px;
}

.table-scroll::-webkit-scrollbar-thumb {
  border-radius: 999px;
  background: rgba(15, 118, 110, 0.3);
}

.pager-wrap {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
}

.drilldown-card {
  margin-top: 12px;
}

.drilldown-summary {
  display: flex;
  gap: 8px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}

:deep(.selected-user-row > td) {
  background: rgba(15, 118, 110, 0.12) !important;
}

@media (max-width: 768px) {
  .hero-panel {
    padding: 12px;
  }

  .hero-content h2 {
    font-size: 24px;
  }

  .hero-actions {
    width: 100%;
  }

  .hero-actions :deep(.el-select),
  .hero-actions :deep(.el-switch),
  .hero-actions :deep(.el-tag),
  .hero-actions :deep(.el-button) {
    width: 100%;
    margin-left: 0;
  }

  .metric-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .trend-strip {
    padding: 10px;
  }

  .trend-item {
    width: calc(50% - 4px);
    justify-content: space-between;
  }

  .chart-section,
  .table-section {
    padding: 10px;
  }

  .section-header h3 {
    font-size: 18px;
  }

  .table-scroll :deep(.el-table) {
    min-width: 880px;
  }

  .chart {
    height: 280px;
  }
}

@media (max-width: 414px) {
  .metric-grid {
    grid-template-columns: 1fr;
  }

  .trend-item {
    width: 100%;
  }

  .toolbar {
    width: 100%;
  }

  .toolbar :deep(.el-select),
  .toolbar :deep(.el-button) {
    width: 100%;
    margin-left: 0;
  }
}
</style>
