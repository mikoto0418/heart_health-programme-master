import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { getChatHistory, getChatSessions, sendChatMessage } from '@/api/chat'

const WELCOME_MESSAGE = '你好，我是你的心理支持助手。你可以直接说现状，我会陪你把问题拆成可执行的小步骤。'

const createMessage = ({
  id,
  conversationId = null,
  role,
  content,
  emotionScore = null,
  source = 'external',
  timestamp = new Date()
}) => ({
  id: id || `${role}-${Date.now()}-${Math.random().toString(16).slice(2)}`,
  conversationId,
  role,
  content,
  emotionScore,
  source,
  timestamp
})

const normalizeDate = (value) => {
  const parsed = value ? new Date(value) : new Date()
  return Number.isNaN(parsed.getTime()) ? new Date() : parsed
}

const createConversationId = () => {
  return `session-${Date.now()}-${Math.random().toString(16).slice(2, 10)}`
}

const buildSessionTitle = (text) => {
  const content = String(text || '').trim()
  return content ? content.slice(0, 20) : '新会话'
}

export const useChatStore = defineStore('chat', () => {
  const messages = ref([])
  const sessions = ref([])
  const activeConversationId = ref('')
  const currentEmotion = ref({ label: '中性', type: 'neutral', score: 0.5 })
  const loading = ref(false)
  const loadingSessions = ref(false)
  const historyLoaded = ref(false)
  const lastError = ref('')
  const lastSendSource = ref('external')
  const lastUserText = ref('')

  const hasMessages = computed(() => messages.value.length > 0)
  const canRetry = computed(() => !!lastUserText.value)

  const sortedSessions = computed(() => {
    return [...sessions.value].sort((a, b) => {
      const aTime = new Date(a.last_message_at || 0).getTime()
      const bTime = new Date(b.last_message_at || 0).getTime()
      return bTime - aTime
    })
  })

  const addMessage = (message) => {
    messages.value.push(createMessage(message))
  }

  const seedWelcomeMessage = () => {
    if (messages.value.length > 0) return
    addMessage({ role: 'ai', content: WELCOME_MESSAGE, source: 'system' })
  }

  const updateCurrentEmotion = (score) => {
    const value = typeof score === 'number' ? score : 0.5
    if (value >= 0.7) {
      currentEmotion.value = { label: '积极', type: 'positive', score: value }
      return
    }
    if (value >= 0.4) {
      currentEmotion.value = { label: '中性', type: 'neutral', score: value }
      return
    }
    currentEmotion.value = { label: '消极', type: 'negative', score: value }
  }

  const syncEmotionByHistory = (history) => {
    const latestUser = [...history].reverse().find(
      (item) => item.role === 'user' && typeof item.emotion_score === 'number'
    )
    if (latestUser) {
      updateCurrentEmotion(latestUser.emotion_score)
    }
  }

  const upsertSession = (session) => {
    const id = session?.conversation_id
    if (!id) return

    const existingIndex = sessions.value.findIndex((item) => item.conversation_id === id)
    if (existingIndex >= 0) {
      sessions.value[existingIndex] = {
        ...sessions.value[existingIndex],
        ...session
      }
      return
    }

    sessions.value.unshift(session)
  }

  const touchSession = (conversationId, previewText, timestamp = new Date()) => {
    if (!conversationId) return

    const existing = sessions.value.find((item) => item.conversation_id === conversationId)
    const payload = {
      conversation_id: conversationId,
      title: existing?.title || buildSessionTitle(previewText),
      message_count: Number(existing?.message_count || 0) + 2,
      created_at: existing?.created_at || new Date(timestamp).toISOString(),
      last_message_at: new Date(timestamp).toISOString(),
      last_message_preview: String(previewText || '').slice(0, 80)
    }
    upsertSession(payload)
  }

  const loadSessions = async () => {
    loadingSessions.value = true
    try {
      const data = await getChatSessions()
      sessions.value = Array.isArray(data?.sessions) ? data.sessions : []

      if (!activeConversationId.value && sessions.value.length > 0) {
        activeConversationId.value = sessions.value[0].conversation_id
      }
      return { success: true }
    } catch (error) {
      lastError.value = error?.response?.data?.error || error?.message || '加载会话列表失败'
      ElMessage.error(lastError.value)
      return { success: false }
    } finally {
      loadingSessions.value = false
    }
  }

  const loadHistory = async ({ conversationId, page = 1, perPage = 200 } = {}) => {
    loading.value = true
    lastError.value = ''

    const targetConversationId = conversationId || activeConversationId.value || ''

    try {
      const params = { page, per_page: perPage }
      if (targetConversationId) {
        params.conversation_id = targetConversationId
      }

      const data = await getChatHistory(params)
      const history = Array.isArray(data?.history) ? data.history : []

      activeConversationId.value = targetConversationId || ''
      messages.value = history.map((item) =>
        createMessage({
          id: item.id,
          conversationId: item.conversation_id,
          role: item.role,
          content: item.content,
          emotionScore: item.role === 'user' ? item.emotion_score : null,
          timestamp: normalizeDate(item.created_at)
        })
      )

      if (messages.value.length === 0) {
        seedWelcomeMessage()
      }

      syncEmotionByHistory(history)
      historyLoaded.value = true
      return { success: true }
    } catch (error) {
      lastError.value = error?.response?.data?.error || error?.message || '加载聊天历史失败'
      ElMessage.error(lastError.value)
      if (!hasMessages.value) {
        seedWelcomeMessage()
      }
      return { success: false }
    } finally {
      loading.value = false
    }
  }

  const startNewConversation = () => {
    const conversationId = createConversationId()
    activeConversationId.value = conversationId
    messages.value = []
    seedWelcomeMessage()

    upsertSession({
      conversation_id: conversationId,
      title: '新会话',
      message_count: 0,
      created_at: new Date().toISOString(),
      last_message_at: new Date().toISOString(),
      last_message_preview: ''
    })

    return conversationId
  }

  const selectConversation = async (conversationId) => {
    if (!conversationId) return { success: false }
    activeConversationId.value = conversationId
    return loadHistory({ conversationId })
  }

  const sendMessage = async (content) => {
    const normalizedContent = (content || '').trim()
    if (!normalizedContent || loading.value) {
      return { success: false }
    }

    lastError.value = ''
    lastUserText.value = normalizedContent

    const conversationId = activeConversationId.value || startNewConversation()

    const userMessage = createMessage({
      role: 'user',
      conversationId,
      content: normalizedContent,
      emotionScore: currentEmotion.value.score
    })
    messages.value.push(userMessage)

    loading.value = true

    try {
      const data = await sendChatMessage({
        message: normalizedContent,
        conversation_id: conversationId
      })

      if (!data?.success) {
        throw new Error(data?.message || '消息发送失败')
      }

      const normalizedConversationId = data.conversation_id || conversationId
      activeConversationId.value = normalizedConversationId

      if (typeof data.emotion_score === 'number') {
        updateCurrentEmotion(data.emotion_score)
        userMessage.emotionScore = data.emotion_score
      }

      const source = data.reply_source || 'external'
      lastSendSource.value = source

      addMessage({
        role: 'ai',
        conversationId: normalizedConversationId,
        content: data.response || '我收到了你的消息。你愿意再具体说说刚刚最难受的点吗？',
        source
      })

      touchSession(normalizedConversationId, normalizedContent, new Date())

      const existing = sessions.value.find((item) => item.conversation_id === normalizedConversationId)
      if (existing && existing.title === '新会话') {
        existing.title = buildSessionTitle(normalizedContent)
      }

      if (source === 'local_fallback') {
        ElMessage.warning('外部模型暂不可用，已切换为本地支持模式。')
      }

      return { success: true, source }
    } catch (error) {
      lastError.value = error?.response?.data?.error || error?.message || '消息发送失败'
      ElMessage.error(lastError.value)

      addMessage({
        role: 'ai',
        conversationId,
        source: 'network_fallback',
        content: '我收到了你的话，但这次连接不稳定。点击“重试上一条”，我们继续。'
      })

      lastSendSource.value = 'network_fallback'
      return { success: false }
    } finally {
      loading.value = false
    }
  }

  const retryLastUserMessage = async () => {
    if (!lastUserText.value) {
      ElMessage.warning('没有可重试的消息')
      return { success: false }
    }
    return sendMessage(lastUserText.value)
  }

  const clearMessages = ({ keepWelcome = true } = {}) => {
    messages.value = []
    if (keepWelcome) {
      seedWelcomeMessage()
    }
  }

  const initChat = async () => {
    await loadSessions()

    if (!activeConversationId.value) {
      startNewConversation()
      return
    }

    await loadHistory({ conversationId: activeConversationId.value })
  }

  return {
    messages,
    sessions,
    sortedSessions,
    activeConversationId,
    currentEmotion,
    loading,
    loadingSessions,
    historyLoaded,
    lastError,
    lastSendSource,
    canRetry,
    initChat,
    sendMessage,
    loadHistory,
    loadSessions,
    startNewConversation,
    selectConversation,
    retryLastUserMessage,
    addMessage,
    updateCurrentEmotion,
    clearMessages,
    seedWelcomeMessage
  }
})