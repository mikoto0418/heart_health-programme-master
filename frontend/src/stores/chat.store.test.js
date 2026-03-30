import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const { messageError, messageWarn } = vi.hoisted(() => ({
  messageError: vi.fn(),
  messageWarn: vi.fn()
}))

vi.mock('element-plus', () => ({
  ElMessage: {
    error: messageError,
    warning: messageWarn
  }
}))

vi.mock('@/api/chat', () => ({
  sendChatMessage: vi.fn(),
  getChatHistory: vi.fn(),
  getChatSessions: vi.fn()
}))

import { getChatHistory, getChatSessions, sendChatMessage } from '@/api/chat'
import { useChatStore } from '@/stores/chat'

describe('chat store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('loads sessions and history on init', async () => {
    getChatSessions.mockResolvedValue({
      sessions: [
        {
          conversation_id: 'session-a',
          title: '最近很焦虑',
          message_count: 2,
          created_at: '2026-02-25T10:00:00',
          last_message_at: '2026-02-25T10:01:00',
          last_message_preview: '最近很焦虑'
        }
      ]
    })

    getChatHistory.mockResolvedValue({
      history: [
        {
          id: 1,
          conversation_id: 'session-a',
          role: 'user',
          content: '最近很焦虑',
          emotion_score: 0.2,
          created_at: '2026-02-25T10:00:00'
        },
        {
          id: 2,
          conversation_id: 'session-a',
          role: 'ai',
          content: '我在，慢慢来。',
          created_at: '2026-02-25T10:01:00'
        }
      ]
    })

    const store = useChatStore()
    await store.initChat()

    expect(store.sessions).toHaveLength(1)
    expect(store.activeConversationId).toBe('session-a')
    expect(store.messages).toHaveLength(2)
    expect(store.currentEmotion.type).toBe('negative')
  })

  it('appends user and ai messages on request success', async () => {
    sendChatMessage.mockResolvedValue({
      success: true,
      response: '测试AI回复',
      emotion_score: 0.82,
      reply_source: 'external',
      conversation_id: 'session-a'
    })

    const store = useChatStore()
    store.activeConversationId = 'session-a'

    await store.sendMessage('  我最近有点焦虑  ')

    expect(sendChatMessage).toHaveBeenCalledWith(
      expect.objectContaining({
        message: '我最近有点焦虑',
        conversation_id: 'session-a'
      })
    )
    expect(store.messages).toHaveLength(2)
    expect(store.messages[0].role).toBe('user')
    expect(store.messages[0].content).toBe('我最近有点焦虑')
    expect(store.messages[0].emotionScore).toBe(0.82)
    expect(store.messages[1].role).toBe('ai')
    expect(store.messages[1].content).toContain('测试AI回复')
    expect(store.currentEmotion.type).toBe('positive')
    expect(store.loading).toBe(false)
  })

  it('shows network fallback when request fails', async () => {
    sendChatMessage.mockRejectedValue(new Error('network failed'))

    const store = useChatStore()
    await store.sendMessage('测试消息')

    expect(store.messages).toHaveLength(3)
    expect(store.messages[1].role).toBe('user')
    expect(store.messages[2].role).toBe('ai')
    expect(store.messages[2].source).toBe('network_fallback')
    expect(store.messages[2].content).toContain('重试上一条')
    expect(messageError).toHaveBeenCalled()
    expect(store.loading).toBe(false)
  })

  it('shows local fallback source when external model is unavailable', async () => {
    sendChatMessage.mockResolvedValue({
      success: true,
      response: '本地支持回复',
      emotion_score: 0.3,
      reply_source: 'local_fallback'
    })

    const store = useChatStore()
    await store.sendMessage('我现在状态不太好')

    expect(store.messages[2].source).toBe('local_fallback')
    expect(store.currentEmotion.type).toBe('negative')
    expect(messageWarn).toHaveBeenCalled()
  })
})
