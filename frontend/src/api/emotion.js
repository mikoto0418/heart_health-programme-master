import request from '@/api/request'

const toEmotionType = (score) => {
  if (score >= 0.7) return 'positive'
  if (score >= 0.4) return 'neutral'
  return 'negative'
}

const toStatus = (score) => {
  if (score >= 0.7) return '状态良好'
  if (score >= 0.4) return '轻微波动'
  return '需要关注'
}

const normalizeTimeline = (timeline = []) => {
  return timeline.map((item, index) => {
    const score = Number(item.score ?? 0.5)
    return {
      id: `${item.timestamp || index}-${index}`,
      created_at: item.timestamp,
      emotion_score: Number(score.toFixed(2)),
      emotion_type: toEmotionType(score),
      confidence: 1,
      keywords: []
    }
  })
}

export const getEmotionHistory = async (params = {}) => {
  const [analysis, summary] = await Promise.all([
    request({
      url: '/emotion/analysis',
      method: 'GET',
      params
    }),
    request({
      url: '/emotion/summary',
      method: 'GET'
    })
  ])

  const records = normalizeTimeline(analysis.timeline)
  const averageScore = Number(summary.average_score ?? analysis.statistics?.average_score ?? 0.5)

  return {
    success: true,
    records,
    summary: {
      status: toStatus(averageScore),
      suggestion: summary.recommendation || '保持规律作息，持续关注情绪变化。'
    }
  }
}

export const getEmotionStatistics = async () => {
  const analysis = await request({
    url: '/emotion/analysis',
    method: 'GET',
    params: { days: 30 }
  })
  const stats = analysis.statistics || {}
  const total = Number(stats.total_messages || 0)
  const positive = Number(stats.positive_count || 0)
  const negative = Number(stats.negative_count || 0)
  const neutral = Math.max(total - positive - negative, 0)

  return {
    success: true,
    statistics: {
      total_messages: total,
      avg_emotion_score: Number((stats.average_score ?? 0.5).toFixed(2)),
      trend: 'stable',
      keywords_cloud: [],
      emotion_distribution: {
        positive,
        neutral,
        negative
      }
    }
  }
}

export const getEmotionTrends = async (params = {}) => {
  const analysis = await request({
    url: '/emotion/analysis',
    method: 'GET',
    params
  })
  const grouped = new Map()

  ;(analysis.timeline || []).forEach((item) => {
    const date = String(item.timestamp || '').slice(0, 10)
    if (!date) return
    const score = Number(item.score ?? 0.5)
    const bucket = grouped.get(date) || { total: 0, count: 0 }
    bucket.total += score
    bucket.count += 1
    grouped.set(date, bucket)
  })

  const trends = Array.from(grouped.entries())
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, bucket]) => ({
      date,
      avg_score: Number((bucket.total / bucket.count).toFixed(2))
    }))

  return {
    success: true,
    trends
  }
}
