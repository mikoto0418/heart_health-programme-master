<template>
  <MainLayout>
    <div class="emotion-page app-page">
      <div class="page-shell emotion-shell">
        <header class="emotion-header">
          <h2 class="section-heading">情绪分析中心</h2>
          <p class="section-subtitle">
            {{ isAdmin ? '先看系统全局，再下钻到每个账号。' : '基于历史对话生成趋势、分布与关键词洞察。' }}
          </p>
        </header>

        <section class="glass-panel filter-panel">
          <span class="filter-label">时间范围</span>
          <el-radio-group v-model="activePeriod" @change="handlePeriodChange">
            <el-radio-button label="7">最近 7 天</el-radio-button>
            <el-radio-button label="30">最近 30 天</el-radio-button>
            <el-radio-button label="90">最近 90 天</el-radio-button>
          </el-radio-group>
          <el-tag v-if="isAdmin" type="success">账号数 {{ filteredInsightUsers.length }}</el-tag>
          <el-button :loading="isAdmin ? loadingAdminData : loadingPersonalData" @click="handleRefresh">
            {{ isAdmin ? '刷新系统视角' : '刷新个人视角' }}
          </el-button>
        </section>

        <template v-if="isAdmin">
          <section class="metric-grid">
            <article class="data-card metric-card">
              <div class="metric-label">系统账号数</div>
              <div class="metric-value">{{ systemCards.total_students ?? 0 }}</div>
              <div class="metric-hint">纳入统计的学生总量</div>
            </article>
            <article class="data-card metric-card">
              <div class="metric-label">活跃账号数</div>
              <div class="metric-value">{{ systemCards.active_students ?? 0 }}</div>
              <div class="metric-hint">周期内有消息的账号数量</div>
            </article>
            <article class="data-card metric-card">
              <div class="metric-label">消息总量</div>
              <div class="metric-value">{{ systemCards.total_user_messages ?? 0 }}</div>
              <div class="metric-hint">该周期内全体账号消息数</div>
            </article>
            <article class="data-card metric-card">
              <div class="metric-label">系统平均情绪分</div>
              <div class="metric-value">{{ formatScore(systemAverageScore) }}</div>
              <div class="metric-hint">趋势：{{ systemTrendText }}</div>
            </article>
          </section>

          <section class="chart-grid">
            <article class="glass-panel chart-panel">
              <header class="panel-header">
                <h3>系统平均情绪趋势</h3>
              </header>
              <LazyEChart
                v-if="systemTrendHasData"
                :option="systemTrendOption"
                :autoresize="true"
                class="chart-body"
              />
              <div v-else class="empty-hint">暂无系统趋势数据</div>
            </article>

            <article class="glass-panel chart-panel">
              <header class="panel-header">
                <h3>低情绪账号关注榜</h3>
              </header>
              <LazyEChart
                v-if="accountRankingHasData"
                :option="accountRankingOption"
                :autoresize="true"
                class="chart-body"
              />
              <div v-else class="empty-hint">暂无账号排名数据</div>
            </article>
          </section>

          <section class="glass-panel records-panel">
            <header class="panel-header account-toolbar">
              <h3>账号情绪明细</h3>
              <div class="account-filter-group">
                <el-input
                  v-model="accountKeyword"
                  clearable
                  placeholder="按学号/用户名搜索"
                  style="width: 220px"
                />
                <el-select v-model="accountSortBy" style="width: 170px">
                  <el-option label="低情绪优先" value="low_emotion" />
                  <el-option label="高消极占比优先" value="high_negative" />
                  <el-option label="高活跃优先" value="high_activity" />
                </el-select>
              </div>
            </header>

            <div class="table-scroll">
              <el-table
                :data="pagedInsightUsers"
                stripe
                border
                :loading="loadingAdminUsers"
                @row-click="handleSelectAccount"
                :row-class-name="accountRowClassName"
              >
                <el-table-column prop="student_id" label="学号" min-width="120" />
                <el-table-column prop="username" label="用户名" min-width="120" />
                <el-table-column label="账号类型" min-width="100">
                  <template #default="{ row }">{{ row.role === 'admin' ? '管理员' : '学生' }}</template>
                </el-table-column>
                <el-table-column prop="message_count" label="消息数" min-width="90" />
                <el-table-column label="平均情绪分" min-width="120">
                  <template #default="{ row }">{{ formatScore(row.avg_emotion_score) }}</template>
                </el-table-column>
                <el-table-column label="消极占比" min-width="120">
                  <template #default="{ row }">{{ formatRatio(row.negative_ratio) }}</template>
                </el-table-column>
                <el-table-column label="最后消息时间" min-width="180">
                  <template #default="{ row }">{{ formatDateTime(row.last_message_at) }}</template>
                </el-table-column>
              </el-table>
            </div>

            <div class="pager-wrap">
              <el-pagination
                background
                layout="total, sizes, prev, pager, next"
                :total="filteredInsightUsers.length"
                :current-page="accountPage"
                :page-size="accountPageSize"
                :page-sizes="[8, 12, 20]"
                @current-change="handleAccountPageChange"
                @size-change="handleAccountPageSizeChange"
              />
            </div>
          </section>

          <section class="glass-panel chart-panel selected-user-panel">
            <header class="panel-header">
              <h3>{{ selectedAccountTitle }}</h3>
            </header>
            <div v-if="selectedAccountDetail" class="drilldown-summary">
              <el-tag>消息数：{{ selectedAccountDetail.summary?.message_count ?? 0 }}</el-tag>
              <el-tag type="success">
                平均情绪分：{{ formatScore(selectedAccountDetail.summary?.avg_emotion_score) }}
              </el-tag>
              <el-tag type="warning">
                平均风险分：{{ formatScore(selectedAccountDetail.summary?.avg_risk_score) }}
              </el-tag>
            </div>
            <LazyEChart
              v-if="selectedTrendHasData"
              :option="selectedTrendOption"
              :autoresize="true"
              class="chart-body"
            />
            <div v-else class="empty-hint">点击上方账号行查看趋势</div>
          </section>
        </template>

        <template v-else>
        <section class="metric-grid">
          <article class="data-card metric-card">
            <div class="metric-label">平均情绪得分</div>
            <div class="metric-value">{{ Number(statistics.avg_emotion_score || 0.5).toFixed(3) }}</div>
            <div class="metric-hint">分值范围 0 - 1，越高表示越积极</div>
          </article>
          <article class="data-card metric-card">
            <div class="metric-label">趋势判断</div>
            <div class="metric-value">{{ trendText }}</div>
            <div class="metric-hint">{{ summary.suggestion || '持续关注情绪波动，保持规律作息。' }}</div>
          </article>
          <article class="data-card metric-card">
            <div class="metric-label">分析记录数</div>
            <div class="metric-value">{{ emotionRecords.length }}</div>
            <div class="metric-hint">覆盖 {{ activePeriod }} 天内的用户消息分析</div>
          </article>
        </section>

        <section class="chart-grid">
          <article class="glass-panel chart-panel">
            <header class="panel-header">
              <h3>情绪趋势</h3>
            </header>
            <LazyEChart
              v-if="trendChartData.series.length > 0"
              :option="trendChartOption"
              :autoresize="true"
              class="chart-body"
            />
            <div v-else class="empty-hint">暂无趋势数据</div>
          </article>

          <article class="glass-panel chart-panel">
            <header class="panel-header">
              <h3>情绪分布</h3>
            </header>
            <LazyEChart
              v-if="distributionChartData.series.length > 0"
              :option="distributionChartOption"
              :autoresize="true"
              class="chart-body"
            />
            <div v-else class="empty-hint">暂无分布数据</div>
          </article>
        </section>

        <section v-if="statistics.keywords_cloud.length > 0" class="glass-panel keywords-panel">
          <header class="panel-header">
            <h3>关键词云</h3>
          </header>
          <div class="keywords-cloud">
            <el-tag
              v-for="keyword in statistics.keywords_cloud"
              :key="keyword.text"
              :type="getKeywordType(keyword.value)"
              class="keyword-tag"
            >
              {{ keyword.text }} · {{ keyword.value }}
            </el-tag>
          </div>
        </section>

        <section class="glass-panel records-panel">
          <header class="panel-header">
            <h3>分析记录</h3>
          </header>

          <div v-if="emotionRecords.length > 0" class="record-list">
            <article
              v-for="record in emotionRecords"
              :key="record.id"
              class="record-item"
              :class="record.emotion_type"
            >
              <div class="record-top">
                <el-tag :type="getEmotionTagType(record.emotion_type)" size="small">
                  {{ getEmotionLabel(record.emotion_type) }}
                </el-tag>
                <span>{{ formatRecordTime(record.created_at) }}</span>
              </div>

              <div class="record-keywords">
                <el-tag v-for="keyword in record.keywords" :key="keyword" size="small" effect="plain">
                  #{{ keyword }}
                </el-tag>
              </div>

              <div class="record-metrics">
                <span>情绪分：{{ Number(record.emotion_score || 0).toFixed(3) }}</span>
                <span>置信度：{{ (Number(record.confidence || 0) * 100).toFixed(1) }}%</span>
              </div>
            </article>
          </div>

          <el-empty v-else description="暂无情绪分析记录" />
        </section>
        </template>
      </div>
    </div>
  </MainLayout>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import MainLayout from '@/components/layout/MainLayout.vue'
import LazyEChart from '@/components/charts/LazyEChart.vue'
import { useAuthStore } from '@/stores/auth'
import { getEmotionHistory, getEmotionStatistics, getEmotionTrends } from '@/api/emotion'
import { getInsightUserDetail, getInsightsOverview, getInsightsUsers } from '@/api/admin'

const activePeriod = ref('7')
const authStore = useAuthStore()
const isAdmin = computed(() => authStore.userInfo?.role === 'admin')

const loadingPersonalData = ref(false)
const loadingAdminData = ref(false)
const loadingAdminUsers = ref(false)

const emotionRecords = ref([])
const statistics = ref({
  total_messages: 0,
  emotion_distribution: { positive: 0, negative: 0, neutral: 0 },
  avg_emotion_score: 0,
  trend: 'stable',
  keywords_cloud: []
})
const summary = ref({})
const trendsData = ref([])

const systemOverview = ref({
  cards: {
    total_students: 0,
    active_students: 0,
    total_user_messages: 0
  },
  trend_summary: {
    label: 'stable',
    recent_avg: 0.5,
    previous_avg: 0.5,
    delta: 0
  },
  charts: {
    avg_emotion_trend: { dates: [], scores: [] }
  }
})
const insightUsers = ref([])
const accountKeyword = ref('')
const accountSortBy = ref('low_emotion')
const accountPage = ref(1)
const accountPageSize = ref(8)
const selectedAccountId = ref(null)
const selectedAccountDetail = ref(null)

const trendText = computed(() => {
  const status = summary.value?.status || statistics.value?.trend
  const map = {
    improving: '持续改善',
    stable: '整体稳定',
    declining: '存在下行'
  }
  return map[status] || String(status || '整体稳定')
})

const trendChartData = computed(() => ({
  dates: trendsData.value.map((item) => item.date),
  series: [
    {
      name: '情绪得分',
      data: trendsData.value.map((item) => item.avg_score)
    }
  ]
}))

const distributionChartData = computed(() => {
  const dist = statistics.value.emotion_distribution || { positive: 0, negative: 0, neutral: 0 }
  return {
    series: [
      {
        data: [
          { name: '积极', value: dist.positive },
          { name: '中性', value: dist.neutral },
          { name: '消极', value: dist.negative }
        ]
      }
    ]
  }
})

const trendChartOption = computed(() => ({
  tooltip: {
    trigger: 'axis',
    formatter: (params) => {
      const data = params[0]
      return `${data.name}<br/>情绪得分：${Number(data.value || 0).toFixed(3)}`
    }
  },
  xAxis: {
    type: 'category',
    data: trendChartData.value.dates
  },
  yAxis: {
    type: 'value',
    min: 0,
    max: 1
  },
  series: [
    {
      name: '情绪得分',
      type: 'line',
      data: trendChartData.value.series[0].data,
      smooth: true,
      symbolSize: 8,
      lineStyle: { width: 3, color: '#0f766e' },
      itemStyle: { color: '#0f766e' },
      areaStyle: {
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(15, 118, 110, 0.28)' },
            { offset: 1, color: 'rgba(15, 118, 110, 0.05)' }
          ]
        }
      }
    }
  ],
  grid: {
    left: '4%',
    right: '4%',
    top: '8%',
    bottom: '6%',
    containLabel: true
  }
}))

const distributionChartOption = computed(() => ({
  tooltip: {
    trigger: 'item'
  },
  legend: {
    bottom: '2%'
  },
  series: [
    {
      name: '情绪分布',
      type: 'pie',
      radius: ['45%', '68%'],
      data: distributionChartData.value.series[0].data,
      itemStyle: {
        color: (params) => {
          const colors = {
            积极: '#0f766e',
            中性: '#2563eb',
            消极: '#f97316'
          }
          return colors[params.name] || '#94a3b8'
        }
      }
    }
  ]
}))

const formatScore = (value) => {
  if (value == null || value === '') return '-'
  return Number(value).toFixed(3)
}

const formatRatio = (value) => {
  if (value == null || value === '') return '-'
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

const systemCards = computed(() => systemOverview.value.cards || {})
const systemTrendSummary = computed(() => systemOverview.value.trend_summary || {})
const systemTrendText = computed(() => {
  const map = {
    improving: '持续改善',
    stable: '整体稳定',
    declining: '存在下行'
  }
  return map[systemTrendSummary.value.label] || '整体稳定'
})

const systemAverageScore = computed(() => {
  if (typeof systemTrendSummary.value.recent_avg === 'number') {
    return systemTrendSummary.value.recent_avg
  }
  const scores = systemOverview.value?.charts?.avg_emotion_trend?.scores || []
  const latest = [...scores].reverse().find((item) => typeof item === 'number')
  return typeof latest === 'number' ? latest : 0.5
})

const filteredInsightUsers = computed(() => {
  const keyword = accountKeyword.value.trim().toLowerCase()
  const users = insightUsers.value.filter((item) => {
    if (!keyword) return true
    const username = String(item.username || '').toLowerCase()
    const studentId = String(item.student_id || '').toLowerCase()
    return username.includes(keyword) || studentId.includes(keyword)
  })

  users.sort((a, b) => {
    if (accountSortBy.value === 'high_negative') {
      return Number(b.negative_ratio || 0) - Number(a.negative_ratio || 0)
    }
    if (accountSortBy.value === 'high_activity') {
      return Number(b.message_count || 0) - Number(a.message_count || 0)
    }
    const scoreA = typeof a.avg_emotion_score === 'number' ? a.avg_emotion_score : 1
    const scoreB = typeof b.avg_emotion_score === 'number' ? b.avg_emotion_score : 1
    return scoreA - scoreB
  })

  return users
})

const pagedInsightUsers = computed(() => {
  const start = (accountPage.value - 1) * accountPageSize.value
  return filteredInsightUsers.value.slice(start, start + accountPageSize.value)
})

const selectedAccountTitle = computed(() => {
  const user = selectedAccountDetail.value?.user
  if (!user) return '账号趋势下钻'
  return `${user.username}（${user.student_id}）趋势`
})

const systemTrendHasData = computed(() =>
  (systemOverview.value?.charts?.avg_emotion_trend?.scores || []).some((item) => typeof item === 'number')
)

const accountRankingHasData = computed(() =>
  filteredInsightUsers.value.some((item) => Number(item.message_count || 0) > 0)
)

const selectedTrendHasData = computed(() => (selectedAccountDetail.value?.daily_trend || []).length > 0)

const systemTrendOption = computed(() => {
  const trend = systemOverview.value?.charts?.avg_emotion_trend || { dates: [], scores: [] }
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: '4%', right: '4%', bottom: '6%', containLabel: true },
    xAxis: { type: 'category', data: trend.dates || [] },
    yAxis: { type: 'value', min: 0, max: 1 },
    series: [
      {
        name: '系统平均情绪分',
        type: 'line',
        smooth: true,
        connectNulls: false,
        data: trend.scores || [],
        itemStyle: { color: '#2563eb' },
        lineStyle: { width: 3, color: '#2563eb' },
        areaStyle: { color: 'rgba(37, 99, 235, 0.16)' }
      }
    ]
  }
})

const accountRankingOption = computed(() => {
  const ranking = [...filteredInsightUsers.value]
    .filter((item) => Number(item.message_count || 0) > 0)
    .sort((a, b) => {
      const scoreA = typeof a.avg_emotion_score === 'number' ? a.avg_emotion_score : 1
      const scoreB = typeof b.avg_emotion_score === 'number' ? b.avg_emotion_score : 1
      return scoreA - scoreB
    })
    .slice(0, 10)
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '4%', right: '4%', bottom: '6%', containLabel: true },
    xAxis: { type: 'value', min: 0, max: 1 },
    yAxis: { type: 'category', data: ranking.map((item) => item.username) },
    series: [
      {
        type: 'bar',
        data: ranking.map((item) => Number(item.avg_emotion_score ?? 0)),
        itemStyle: { color: '#f97316' }
      }
    ]
  }
})

const selectedTrendOption = computed(() => {
  const trend = selectedAccountDetail.value?.daily_trend || []
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: '4%', right: '4%', bottom: '6%', containLabel: true },
    xAxis: { type: 'category', data: trend.map((item) => item.date) },
    yAxis: { type: 'value', min: 0, max: 1 },
    series: [
      {
        name: '平均情绪分',
        type: 'line',
        smooth: true,
        data: trend.map((item) => item.avg_emotion_score),
        itemStyle: { color: '#0f766e' },
        lineStyle: { width: 3, color: '#0f766e' },
        areaStyle: { color: 'rgba(15, 118, 110, 0.16)' }
      }
    ]
  }
})

const getEmotionLabel = (type) => {
  const labels = {
    positive: '积极',
    negative: '消极',
    neutral: '中性'
  }
  return labels[type] || type
}

const getEmotionTagType = (type) => {
  const types = {
    positive: 'success',
    negative: 'warning',
    neutral: 'info'
  }
  return types[type] || 'info'
}

const getKeywordType = (value) => {
  if (value > 5) return 'danger'
  if (value > 2) return 'warning'
  return 'success'
}

const formatRecordTime = (timeStr) => {
  const date = new Date(timeStr)
  if (Number.isNaN(date.getTime())) return '-'
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hour = String(date.getHours()).padStart(2, '0')
  const minute = String(date.getMinutes()).padStart(2, '0')
  return `${month}-${day} ${hour}:${minute}`
}

const loadEmotionData = async () => {
  loadingPersonalData.value = true
  try {
    const [historyRes, statsRes, trendsRes] = await Promise.all([
      getEmotionHistory({ days: Number(activePeriod.value) }),
      getEmotionStatistics(),
      getEmotionTrends({ days: Number(activePeriod.value) })
    ])

    if (historyRes.success) {
      emotionRecords.value = historyRes.records || []
      summary.value = historyRes.summary || {}
    }

    if (statsRes.success) {
      statistics.value = {
        ...statistics.value,
        ...statsRes.statistics,
        keywords_cloud: statsRes.statistics?.keywords_cloud || []
      }
    }

    if (trendsRes.success) {
      trendsData.value = trendsRes.trends || []
    }
  } catch (error) {
    ElMessage.error('加载情绪数据失败')
    console.error('加载情绪数据失败:', error)
  } finally {
    loadingPersonalData.value = false
  }
}

const loadAdminOverview = async () => {
  const data = await getInsightsOverview({ days: Number(activePeriod.value) })
  systemOverview.value = data?.overview || systemOverview.value
}

const loadAdminUsers = async () => {
  loadingAdminUsers.value = true
  try {
    const perPage = 200
    let page = 1
    let totalPages = 1
    const allUsers = []
    do {
      const data = await getInsightsUsers({
        days: Number(activePeriod.value),
        page,
        per_page: perPage,
        include_admin: true
      })
      allUsers.push(...(data?.users || []))
      totalPages = Number(data?.pages || 1)
      page += 1
    } while (page <= totalPages)

    insightUsers.value = allUsers

    if (selectedAccountId.value && !allUsers.some((item) => item.user_id === selectedAccountId.value)) {
      selectedAccountId.value = null
      selectedAccountDetail.value = null
    }
  } finally {
    loadingAdminUsers.value = false
  }
}

const loadSelectedAccountDetail = async (userId) => {
  if (!userId) return
  const detail = await getInsightUserDetail(userId, {
    days: Number(activePeriod.value),
    include_admin: true
  })
  selectedAccountDetail.value = detail
}

const loadAdminData = async () => {
  loadingAdminData.value = true
  try {
    await Promise.all([loadAdminOverview(), loadAdminUsers()])
    if (!selectedAccountId.value) {
      const first = insightUsers.value.find((item) => Number(item.message_count || 0) > 0) || insightUsers.value[0]
      if (first) {
        selectedAccountId.value = first.user_id
      }
    }
    if (selectedAccountId.value) {
      await loadSelectedAccountDetail(selectedAccountId.value)
    }
  } catch (error) {
    ElMessage.error('加载系统情绪数据失败')
    console.error('加载系统情绪数据失败:', error)
  } finally {
    loadingAdminData.value = false
  }
}

const handleSelectAccount = async (row) => {
  if (!row?.user_id) return
  selectedAccountId.value = row.user_id
  try {
    await loadSelectedAccountDetail(row.user_id)
  } catch (error) {
    ElMessage.error('加载账号趋势失败')
    console.error('加载账号趋势失败:', error)
  }
}

const accountRowClassName = ({ row }) =>
  row.user_id === selectedAccountId.value ? 'selected-account-row' : ''

const handleAccountPageChange = (page) => {
  accountPage.value = page
}

const handleAccountPageSizeChange = (size) => {
  accountPageSize.value = size
  accountPage.value = 1
}

const handlePeriodChange = async () => {
  accountPage.value = 1
  if (isAdmin.value) {
    await loadAdminData()
    return
  }
  await loadEmotionData()
}

const handleRefresh = async () => {
  if (isAdmin.value) {
    await loadAdminData()
    return
  }
  await loadEmotionData()
}

watch([accountKeyword, accountSortBy], () => {
  accountPage.value = 1
})

onMounted(async () => {
  if (isAdmin.value) {
    await loadAdminData()
    return
  }
  await loadEmotionData()
})
</script>

<style scoped lang="scss">
.emotion-page {
  height: 100%;
  overflow-y: auto;
}

.emotion-shell {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.emotion-header {
  padding: 10px 4px 4px;
}

.filter-panel {
  padding: 14px 16px;
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}

.filter-label {
  font-size: 13px;
  color: var(--text-light);
}

.metric-grid {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
}

.metric-card {
  padding: 16px;
}

.metric-label {
  font-size: 13px;
  color: var(--text-light);
}

.metric-value {
  margin-top: 10px;
  font-size: 32px;
  line-height: 1.1;
  font-weight: 800;
  color: var(--text-primary);
}

.metric-hint {
  margin-top: 8px;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.6;
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.chart-panel {
  padding: 14px;
}

.panel-header h3 {
  margin: 0;
  font-size: 18px;
  color: var(--text-primary);
}

.account-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.account-filter-group {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.chart-body {
  width: 100%;
  height: 320px;
}

.empty-hint {
  min-height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-light);
}

.keywords-panel {
  padding: 14px;
}

.keywords-cloud {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.keyword-tag {
  margin: 0;
}

.records-panel {
  padding: 14px;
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
  background: rgba(15, 118, 110, 0.28);
}

.pager-wrap {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
}

.selected-user-panel {
  margin-bottom: 2px;
}

.drilldown-summary {
  margin-top: 10px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.record-list {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.record-item {
  border-radius: 14px;
  border: 1px solid var(--border-color);
  background: #fff;
  padding: 12px;
}

.record-item.positive {
  border-left: 4px solid #0f766e;
}

.record-item.neutral {
  border-left: 4px solid #2563eb;
}

.record-item.negative {
  border-left: 4px solid #f97316;
}

.record-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: var(--text-light);
  font-size: 12px;
}

.record-keywords {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.record-metrics {
  margin-top: 10px;
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--text-secondary);
  font-size: 12px;
}

:deep(.selected-account-row > td) {
  background: rgba(15, 118, 110, 0.12) !important;
}

@media (max-width: 1024px) {
  .chart-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .filter-panel {
    padding: 12px;
  }

  .account-filter-group {
    width: 100%;
  }

  .account-filter-group :deep(.el-input),
  .account-filter-group :deep(.el-select) {
    width: 100% !important;
  }

  .table-scroll :deep(.el-table) {
    min-width: 840px;
  }

  .chart-body,
  .empty-hint {
    min-height: 280px;
    height: 280px;
  }
}
</style>
