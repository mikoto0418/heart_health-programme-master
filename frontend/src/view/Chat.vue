<template>
  <MainLayout>
    <section class="chat-page">
      <div class="chat-shell fade-in">
        <aside class="insight-panel">
          <div class="panel-head">
            <h2>心绪会话舱</h2>
            <p>先稳定，再表达，再行动。</p>
          </div>

          <div v-if="showEmotionCard" class="emotion-card" :class="`emotion-${currentEmotion.type}`">
            <div class="emotion-label">当前情绪</div>
            <div class="emotion-value">{{ currentEmotion.label }}</div>
            <div class="emotion-score">情绪分 {{ currentEmotion.score.toFixed(2) }}</div>
          </div>

          <div class="session-section">
            <div class="section-title">历史会话</div>
            <el-button type="primary" plain class="new-session-btn" :icon="Plus" @click="handleCreateSession">
              新建会话
            </el-button>

            <div class="session-list">
              <button
                v-for="session in sessions"
                :key="session.conversation_id"
                type="button"
                class="session-item"
                :class="{ active: session.conversation_id === activeConversationId }"
                @click="handleSelectSession(session.conversation_id)"
              >
                <div class="session-title">{{ session.title || '新会话' }}</div>
                <div class="session-meta">
                  <span>{{ formatSessionTime(session.last_message_at) }}</span>
                  <span>{{ session.message_count || 0 }} 条</span>
                </div>
              </button>
            </div>
          </div>

          <div class="prompt-section">
            <div class="section-title">一键开聊</div>
            <button
              v-for="prompt in quickPrompts"
              :key="prompt"
              type="button"
              class="quick-chip"
              @click="usePrompt(prompt)"
            >
              <el-icon><MagicStick /></el-icon>
              <span>{{ prompt }}</span>
            </button>
          </div>

          <div class="panel-actions">
            <el-button :icon="RefreshRight" @click="reloadHistory" :loading="loading || loadingSessions">
              同步历史
            </el-button>
            <el-button :icon="Delete" plain @click="clearConversation">清空会话</el-button>
          </div>
        </aside>

        <div class="conversation-panel">
          <header class="conversation-header">
            <div>
              <h3>聊天</h3>
              <p>你可以直接说现状，我会按“情绪-问题-行动”帮你整理。</p>
            </div>
            <div class="status-group">
              <el-tag v-if="isFallbackMode" type="warning" effect="light">
                <el-icon><Cpu /></el-icon>
                本地支持模式
              </el-tag>
              <el-tag v-else type="success" effect="light">
                <el-icon><Opportunity /></el-icon>
                外部模型在线
              </el-tag>
            </div>
          </header>

          <div v-if="lastError" class="error-banner">
            <span>{{ lastError }}</span>
            <el-button
              type="warning"
              plain
              size="small"
              :disabled="!canRetry || loading"
              @click="retryLast"
            >
              重试上一条
            </el-button>
          </div>

          <main ref="messagesContainer" class="messages-container">
            <div class="day-divider">今天 · 心晴港湾</div>

            <article
              v-for="message in messages"
              :key="message.id"
              class="message-row"
              :class="`role-${message.role}`"
            >
              <div class="avatar" :class="`avatar-${message.role}`">
                <el-icon v-if="message.role === 'ai'"><ChatRound /></el-icon>
                <span v-else>{{ userInitial }}</span>
              </div>

              <div class="message-main">
                <div class="bubble" :class="`bubble-${message.role}`">
                  <div
                    v-if="message.role === 'ai'"
                    class="bubble-markdown"
                    v-html="renderMarkdown(message.content)"
                  />
                  <p v-else class="bubble-text">{{ message.content }}</p>
                </div>
                <div class="message-meta">
                  <span>{{ formatTime(message.timestamp) }}</span>
                  <span v-if="message.role === 'ai' && message.source === 'local_fallback'" class="source-chip">
                    本地支持
                  </span>
                </div>
              </div>
            </article>

            <article v-if="loading" class="message-row role-ai">
              <div class="avatar avatar-ai">
                <el-icon><ChatRound /></el-icon>
              </div>
              <div class="message-main">
                <div class="bubble bubble-ai waiting-bubble">
                  <div class="typing-bubble">
                    <span class="dot" />
                    <span class="dot" />
                    <span class="dot" />
                  </div>
                  <div class="waiting-text">{{ waitingTips[waitingTipIndex] }}</div>
                </div>
              </div>
            </article>
          </main>

          <footer class="composer-section">
            <div class="composer-input">
              <el-input
                v-model="inputMessage"
                class="composer-textarea"
                type="textarea"
                :rows="1"
                :autosize="{ minRows: 1, maxRows: 4 }"
                placeholder="把你现在最真实的感受告诉我..."
                resize="none"
                @keydown="handleKeydown"
              />
              <el-button
                class="retry-btn"
                type="warning"
                plain
                :disabled="!canRetry || loading"
                @click="retryLast"
              >
                重试上一条
              </el-button>
              <el-button
                type="primary"
                class="send-btn"
                :disabled="!inputMessage.trim() || loading"
                :icon="Promotion"
                @click="sendMessage"
              >
                发送
              </el-button>
            </div>
            <div class="composer-hint">Enter 发送，Shift + Enter 换行</div>
          </footer>
        </div>
      </div>
    </section>
  </MainLayout>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import MarkdownIt from 'markdown-it'
import { ElMessageBox } from 'element-plus'
import {
  ChatRound,
  Cpu,
  Delete,
  MagicStick,
  Opportunity,
  Plus,
  Promotion,
  RefreshRight
} from '@element-plus/icons-vue'

import MainLayout from '@/components/layout/MainLayout.vue'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'

const authStore = useAuthStore()
const chatStore = useChatStore()
const markdown = new MarkdownIt({
  html: false,
  breaks: true,
  linkify: true
})

const inputMessage = ref('')
const messagesContainer = ref(null)
const waitingTipIndex = ref(0)
let waitingTimer = null

const waitingTips = [
  '我在整理你的表达，请稍等片刻...',
  '正在匹配更合适的回应方式...',
  '快好了，我会给你一个清晰回复...'
]

const quickPrompts = [
  '我现在很焦虑，不知道从哪开始调整',
  '今天心情很低落，想有人陪我理一理',
  '最近压力很大，睡不踏实',
  '帮我做一个今晚能执行的减压计划'
]

const userInitial = computed(() => authStore.userInitial)
const messages = computed(() => chatStore.messages)
const sessions = computed(() => chatStore.sortedSessions)
const activeConversationId = computed(() => chatStore.activeConversationId)
const loading = computed(() => chatStore.loading)
const loadingSessions = computed(() => chatStore.loadingSessions)
const currentEmotion = computed(() => chatStore.currentEmotion)
const lastError = computed(() => chatStore.lastError)
const canRetry = computed(() => chatStore.canRetry)
const isFallbackMode = computed(() => chatStore.lastSendSource === 'local_fallback')
const showEmotionCard = computed(() => authStore.userInfo?.role === 'admin')

const renderMarkdown = (content) => {
  return markdown.render(content || '')
}

const formatTime = (timestamp) => {
  const date = new Date(timestamp)
  if (Number.isNaN(date.getTime())) return '--:--'
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

const formatSessionTime = (timestamp) => {
  if (!timestamp) return '--'
  const date = new Date(timestamp)
  if (Number.isNaN(date.getTime())) return '--'

  const now = new Date()
  const isToday = date.toDateString() === now.toDateString()
  if (isToday) {
    return formatTime(date)
  }
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${month}-${day}`
}

const scrollToBottom = () => {
  if (!messagesContainer.value) return
  messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
}

const sendMessage = async () => {
  const text = inputMessage.value.trim()
  if (!text) return

  inputMessage.value = ''
  await chatStore.sendMessage(text)
  await nextTick()
  scrollToBottom()
}

const usePrompt = async (prompt) => {
  inputMessage.value = prompt
  await sendMessage()
}

const handleKeydown = (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    sendMessage()
  }
}

const reloadHistory = async () => {
  await chatStore.loadSessions()
  if (activeConversationId.value) {
    await chatStore.loadHistory({ conversationId: activeConversationId.value })
  } else {
    chatStore.startNewConversation()
  }
  await nextTick()
  scrollToBottom()
}

const handleCreateSession = async () => {
  chatStore.startNewConversation()
  await nextTick()
  scrollToBottom()
}

const handleSelectSession = async (conversationId) => {
  await chatStore.selectConversation(conversationId)
  await nextTick()
  scrollToBottom()
}

const clearConversation = async () => {
  try {
    await ElMessageBox.confirm('确认清空当前聊天记录吗？该操作仅清空当前页面缓存。', '提示', {
      type: 'warning',
      confirmButtonText: '清空',
      cancelButtonText: '取消'
    })
    chatStore.clearMessages({ keepWelcome: true })
    await nextTick()
    scrollToBottom()
  } catch {
    // 用户取消
  }
}

const retryLast = async () => {
  await chatStore.retryLastUserMessage()
  await nextTick()
  scrollToBottom()
}

const stopWaitingAnimation = () => {
  if (waitingTimer) {
    clearInterval(waitingTimer)
    waitingTimer = null
  }
}

const startWaitingAnimation = () => {
  stopWaitingAnimation()
  waitingTipIndex.value = 0
  waitingTimer = setInterval(() => {
    waitingTipIndex.value = (waitingTipIndex.value + 1) % waitingTips.length
  }, 1200)
}

watch(
  () => [messages.value.length, loading.value],
  async () => {
    await nextTick()
    scrollToBottom()
  }
)

watch(
  () => loading.value,
  (isLoading) => {
    if (isLoading) {
      startWaitingAnimation()
      return
    }
    stopWaitingAnimation()
  }
)

onMounted(async () => {
  await chatStore.initChat()
  await nextTick()
  scrollToBottom()
})

onUnmounted(() => {
  stopWaitingAnimation()
})
</script>

<style scoped lang="scss">
.chat-page {
  height: 100%;
  min-height: 0;
  padding: 12px;
  overflow: hidden;
}

.chat-shell {
  height: 100%;
  min-height: 0;
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 14px;
}

.insight-panel {
  border-radius: var(--radius-lg);
  border: 1px solid rgba(255, 255, 255, 0.45);
  background: linear-gradient(165deg, rgba(255, 255, 255, 0.9), rgba(234, 244, 241, 0.92));
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 0;
}

.panel-head h2 {
  margin: 0;
  font-size: 24px;
  font-weight: 800;
  color: var(--text-primary);
}

.panel-head p {
  margin: 8px 0 0;
  font-size: 13px;
  color: var(--text-light);
}

.emotion-card {
  border-radius: var(--radius-md);
  padding: 14px;
  color: #fff;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.25),
    0 10px 26px rgba(15, 118, 110, 0.24);
}

.emotion-card.emotion-positive {
  background: linear-gradient(140deg, #0f766e, #14b8a6);
}

.emotion-card.emotion-neutral {
  background: linear-gradient(140deg, #0284c7, #2563eb);
}

.emotion-card.emotion-negative {
  background: linear-gradient(140deg, #f97316, #dc2626);
}

.emotion-label {
  font-size: 12px;
  opacity: 0.9;
}

.emotion-value {
  margin-top: 6px;
  font-size: 24px;
  font-weight: 800;
}

.emotion-score {
  margin-top: 4px;
  font-size: 12px;
  opacity: 0.9;
}

.prompt-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.session-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.new-session-btn {
  width: 100%;
  border-radius: 12px;
  font-weight: 600;
}

.session-list {
  max-height: 220px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.session-list::-webkit-scrollbar {
  width: 6px;
}

.session-list::-webkit-scrollbar-thumb {
  border-radius: 999px;
  background: rgba(15, 118, 110, 0.35);
}

.session-item {
  width: 100%;
  border: 1px solid #d5e3e0;
  background: #fff;
  border-radius: 12px;
  padding: 8px 10px;
  text-align: left;
  cursor: pointer;
  transition: all var(--motion-fast) ease;
}

.session-item:hover {
  border-color: rgba(15, 118, 110, 0.35);
  box-shadow: 0 8px 18px rgba(15, 118, 110, 0.14);
}

.session-item.active {
  border-color: rgba(15, 118, 110, 0.45);
  background: linear-gradient(130deg, rgba(15, 118, 110, 0.1), rgba(20, 184, 166, 0.08));
}

.session-title {
  font-size: 13px;
  color: #0f172a;
  font-weight: 600;
  line-height: 1.4;
}

.session-meta {
  margin-top: 4px;
  display: flex;
  justify-content: space-between;
  color: #64748b;
  font-size: 12px;
}

.section-title {
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
}

.quick-chip {
  width: 100%;
  border: 1px solid #d5e3e0;
  background: #fff;
  color: var(--text-secondary);
  border-radius: 12px;
  padding: 9px 10px;
  display: flex;
  gap: 8px;
  align-items: center;
  font-size: 13px;
  text-align: left;
  cursor: pointer;
  transition: all 0.2s ease;
}

.quick-chip span {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.quick-chip:hover {
  transform: translateY(-1px);
  border-color: rgba(15, 118, 110, 0.4);
  box-shadow: 0 10px 20px rgba(15, 118, 110, 0.15);
}

.panel-actions {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.panel-actions :deep(.el-button) {
  width: 100%;
  margin-left: 0;
}

.conversation-panel {
  height: 100%;
  border-radius: var(--radius-lg);
  border: 1px solid rgba(255, 255, 255, 0.45);
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(248, 252, 251, 0.9));
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.conversation-header {
  padding: 16px 20px;
  border-bottom: 1px solid #d9e6e3;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.95), rgba(245, 251, 249, 0.9));
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.conversation-header h3 {
  margin: 0;
  font-size: 24px;
  font-weight: 800;
  color: #0f172a;
}

.conversation-header p {
  margin: 6px 0 0;
  color: var(--text-light);
  font-size: 13px;
}

.status-group :deep(.el-tag) {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.error-banner {
  margin: 10px 16px 0;
  border-radius: 12px;
  border: 1px solid #fecaca;
  background: #fef2f2;
  color: #b91c1c;
  padding: 8px 10px;
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.messages-container {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 18px 24px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  scroll-behavior: smooth;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior: contain;
}

.day-divider {
  margin: 2px auto 8px;
  padding: 6px 12px;
  border-radius: 999px;
  background: #e9f8f5;
  color: #0f766e;
  font-size: 12px;
  font-weight: 600;
}

.message-row {
  display: flex;
  gap: 10px;
}

.message-row.role-user {
  flex-direction: row-reverse;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  font-weight: 700;
}

.avatar-ai {
  background: #dbece8;
  color: #0d5f59;
}

.avatar-user {
  background: linear-gradient(135deg, var(--accent-500), #0f766e);
  color: #fff;
}

.message-main {
  max-width: min(78%, 760px);
}

.message-row.role-user .message-main {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

.bubble {
  border-radius: 16px;
  padding: 12px 14px;
  border: 1px solid transparent;
}

.bubble-ai {
  background: #f8fcfb;
  border-color: #d5e3e0;
}

.bubble-user {
  background: linear-gradient(135deg, var(--accent-500), #0f766e);
  color: #fff;
  box-shadow: 0 10px 22px rgba(37, 99, 235, 0.2);
}

.bubble-text {
  margin: 0;
  line-height: 1.7;
  white-space: pre-wrap;
  font-size: 14px;
}

.bubble-markdown {
  font-size: 14px;
  line-height: 1.7;
  word-break: break-word;
}

.bubble-markdown :deep(p) {
  margin: 0 0 10px;
}

.bubble-markdown :deep(p:last-child) {
  margin-bottom: 0;
}

.bubble-markdown :deep(ul),
.bubble-markdown :deep(ol) {
  margin: 0 0 10px 20px;
  padding: 0;
}

.bubble-markdown :deep(li) {
  margin: 4px 0;
}

.bubble-markdown :deep(strong) {
  font-weight: 700;
}

.bubble-markdown :deep(blockquote) {
  margin: 8px 0;
  padding: 6px 10px;
  border-left: 3px solid #5eead4;
  background: #edfdfa;
  color: #334155;
}

.bubble-markdown :deep(code) {
  font-family: 'Consolas', 'Monaco', monospace;
  background: #e2e8f0;
  border-radius: 4px;
  padding: 1px 4px;
  font-size: 13px;
}

.bubble-markdown :deep(pre) {
  margin: 10px 0;
  background: #0f172a;
  color: #e2e8f0;
  border-radius: 8px;
  padding: 10px;
  overflow-x: auto;
}

.bubble-markdown :deep(pre code) {
  background: transparent;
  padding: 0;
  color: inherit;
}

.bubble-markdown :deep(a) {
  color: #0f766e;
  text-decoration: underline;
}

.message-meta {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-light);
  display: flex;
  align-items: center;
  gap: 8px;
}

.source-chip {
  background: #fef3c7;
  border: 1px solid #fcd34d;
  color: #92400e;
  border-radius: 999px;
  padding: 2px 8px;
}

.typing-bubble {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.waiting-bubble {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.waiting-text {
  color: var(--text-secondary);
  font-size: 13px;
  animation: fadeSlide 1.2s ease-in-out infinite;
}

.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #94a3b8;
  animation: pulse 1.2s ease-in-out infinite;
}

.dot:nth-child(2) {
  animation-delay: 0.15s;
}

.dot:nth-child(3) {
  animation-delay: 0.3s;
}

@keyframes pulse {
  0%,
  80%,
  100% {
    opacity: 0.3;
    transform: translateY(0);
  }

  40% {
    opacity: 1;
    transform: translateY(-2px);
  }
}

@keyframes fadeSlide {
  0%,
  100% {
    opacity: 0.6;
    transform: translateY(0);
  }

  50% {
    opacity: 1;
    transform: translateY(-1px);
  }
}

.composer-section {
  border-top: 1px solid #d7e6e2;
  background: rgba(255, 255, 255, 0.9);
  padding: 12px 16px 14px;
}

.composer-input {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  gap: 10px;
  align-items: flex-end;
}

.composer-textarea {
  min-width: 0;
}

.retry-btn {
  min-width: 108px;
  height: 42px;
  border-radius: 12px;
  font-weight: 600;
}

.composer-hint {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-light);
}

.send-btn {
  min-width: 88px;
  height: 42px;
  border-radius: 12px;
  font-weight: 600;
}

:deep(.el-textarea__inner) {
  border-radius: 12px;
  border: 1px solid #cddfdb;
  padding: 10px 12px;
  line-height: 1.6;
}

:deep(.el-textarea__inner:focus) {
  border-color: rgba(15, 118, 110, 0.55);
  box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.15);
}

@media (max-width: 1024px) {
  .chat-shell {
    grid-template-columns: 1fr;
    height: 100%;
  }

  .insight-panel {
    border-radius: 18px;
    order: 2;
  }

  .conversation-panel {
    order: 1;
  }

  .panel-actions {
    flex-direction: row;
    flex-wrap: wrap;
  }

  .panel-actions :deep(.el-button) {
    width: auto;
    flex: 1;
  }
}

@media (max-width: 768px) {
  .chat-page {
    padding: 8px;
  }

  .conversation-header {
    padding: 12px 14px;
    flex-direction: column;
    align-items: flex-start;
  }

  .conversation-header h3 {
    font-size: 20px;
  }

  .status-group {
    width: 100%;
  }

  .status-group :deep(.el-tag) {
    width: 100%;
    justify-content: center;
  }

  .messages-container {
    padding: 14px;
  }

  .message-main {
    max-width: 88%;
  }

  .composer-section {
    padding: 10px;
  }

  .composer-input {
    grid-template-columns: 1fr;
  }

  .retry-btn,
  .send-btn {
    width: 100%;
    min-width: 100px;
    height: 40px;
  }
}

@media (max-width: 414px) {
  .chat-page {
    padding: 6px;
  }

  .panel-head h2 {
    font-size: 21px;
  }

  .message-main {
    max-width: 92%;
  }

  .bubble {
    padding: 10px 12px;
  }

  .composer-hint {
    text-align: center;
  }
}

@media (max-width: 390px) {
  .insight-panel {
    padding: 14px;
  }

  .messages-container {
    padding: 12px;
  }

  .section-title {
    font-size: 12px;
  }
}

@media (max-width: 375px) {
  .quick-chip {
    font-size: 12px;
    padding: 8px 9px;
  }

  .composer-section {
    padding: 8px;
  }
}
</style>
