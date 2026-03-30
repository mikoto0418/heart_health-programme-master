<template>
  <div class="main-layout">
    <header class="layout-header">
      <div class="header-content">
        <div class="header-left" @click="goTo('/chat')">
          <div class="logo-mark">
            <el-icon><Opportunity /></el-icon>
          </div>
          <div class="brand-copy">
            <h1>心晴港湾</h1>
            <p>AI 心理支持平台</p>
          </div>
        </div>

        <nav class="header-nav" aria-label="主导航">
          <el-button
            v-for="item in visibleNavItems"
            :key="item.path"
            text
            class="nav-btn"
            :class="{ active: isActiveRoute(item.path) }"
            @click="goTo(item.path)"
          >
            {{ item.label }}
          </el-button>
        </nav>

        <div class="header-right">
          <SystemStatus />

          <div v-if="isAdmin" class="emotion-status" :class="`emotion-${currentEmotion.type}`">
            <span class="emotion-label">当前情绪</span>
            <span class="emotion-value">{{ currentEmotion.label }}</span>
          </div>

          <el-dropdown @command="handleUserCommand" trigger="click">
            <div class="user-menu-trigger">
              <div class="user-avatar">{{ userInitial }}</div>
              <span class="username">{{ userInfo.username || '用户' }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>

            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-if="isAdmin" command="emotion">
                  <el-icon><DataAnalysis /></el-icon>
                  情绪分析
                </el-dropdown-item>
                <el-dropdown-item command="knowledge">
                  <el-icon><Reading /></el-icon>
                  知识库
                </el-dropdown-item>
                <el-dropdown-item command="emergency" divided>
                  <el-icon><Warning /></el-icon>
                  紧急求助
                </el-dropdown-item>
                <el-dropdown-item v-if="isAdmin" command="admin" divided>
                  <el-icon><DataLine /></el-icon>
                  管理中心
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </header>

    <main class="layout-main">
      <slot />
    </main>

    <el-tooltip content="紧急求助" placement="left">
      <button type="button" class="emergency-float-btn" @click="goToEmergency">
        <el-icon><Warning /></el-icon>
      </button>
    </el-tooltip>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import {
  ArrowDown,
  DataAnalysis,
  DataLine,
  Opportunity,
  Reading,
  SwitchButton,
  Warning
} from '@element-plus/icons-vue'

import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'
import SystemStatus from '@/components/system/SystemStatus.vue'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const chatStore = useChatStore()

const userInfo = computed(() => authStore.user || {})
const userInitial = computed(() => authStore.userInitial)
const currentEmotion = computed(() => chatStore.currentEmotion)
const isAdmin = computed(() => authStore.userInfo?.role === 'admin')

const navItems = [
  { label: '聊天', path: '/chat' },
  { label: '情绪分析', path: '/emotion', adminOnly: true },
  { label: '知识库', path: '/knowledge' },
  { label: '紧急求助', path: '/emergency' },
  { label: '管理中心', path: '/admin', adminOnly: true }
]

const visibleNavItems = computed(() => navItems.filter((item) => !item.adminOnly || isAdmin.value))

const isActiveRoute = (path) => route.path === path

const goTo = (path) => {
  if (route.path === path) return
  router.push(path)
}

const handleUserCommand = (command) => {
  if (command === 'emotion') goTo('/emotion')
  if (command === 'knowledge') goTo('/knowledge')
  if (command === 'emergency') goTo('/emergency')
  if (command === 'admin') goTo('/admin')
  if (command === 'logout') handleLogout()
}

const goToEmergency = () => {
  goTo('/emergency')
}

const handleLogout = () => {
  ElMessageBox.confirm('确认退出登录吗？', '提示', {
    confirmButtonText: '确认退出',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    authStore.logout()
    router.push('/login')
  })
}
</script>

<style scoped lang="scss">
.main-layout {
  height: 100vh;
  height: 100dvh;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.layout-header {
  position: sticky;
  top: 0;
  z-index: 1000;
  padding: 12px 16px 0;
  background: transparent;
}

.header-content {
  max-width: 1320px;
  margin: 0 auto;
  min-height: 74px;
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, 0.48);
  background: linear-gradient(145deg, rgba(255, 255, 255, 0.92), rgba(244, 251, 249, 0.88));
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(16px);
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 14px;
}

.header-left {
  min-width: 200px;
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
}

.logo-mark {
  width: 42px;
  height: 42px;
  border-radius: 14px;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(140deg, var(--brand-500), #14b8a6);
  box-shadow: 0 12px 24px rgba(15, 118, 110, 0.25);

  .el-icon {
    font-size: 22px;
  }
}

.brand-copy {
  h1 {
    margin: 0;
    font-size: 20px;
    line-height: 1.1;
    color: var(--text-primary);
  }

  p {
    margin: 4px 0 0;
    font-size: 12px;
    color: var(--text-light);
  }
}

.header-nav {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 6px;
  overflow-x: auto;
  scrollbar-width: none;
}

.header-nav::-webkit-scrollbar {
  display: none;
}

.nav-btn {
  border-radius: 999px;
  color: #425466;
  font-weight: 600;
  white-space: nowrap;
  padding: 8px 14px;
  transition: all var(--motion-fast) ease;
}

.nav-btn:hover {
  color: var(--brand-600);
  background: rgba(15, 118, 110, 0.1);
}

.nav-btn.active {
  color: #fff;
  background: linear-gradient(140deg, var(--brand-500), #14b8a6);
  box-shadow: 0 8px 16px rgba(15, 118, 110, 0.25);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.emotion-status {
  border-radius: 999px;
  border: 1px solid var(--border-color);
  padding: 8px 12px;
  display: flex;
  gap: 8px;
  align-items: center;
  background: #fff;
}

.emotion-label {
  font-size: 12px;
  color: var(--text-light);
}

.emotion-value {
  font-size: 13px;
  font-weight: 700;
}

.emotion-positive .emotion-value {
  color: #15803d;
}

.emotion-neutral .emotion-value {
  color: #0f766e;
}

.emotion-negative .emotion-value {
  color: #c2410c;
}

.user-menu-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 999px;
  border: 1px solid var(--border-color);
  background: #fff;
  transition: all var(--motion-fast) ease;
}

.user-menu-trigger:hover {
  border-color: rgba(15, 118, 110, 0.35);
  box-shadow: var(--shadow-sm);
}

.user-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: linear-gradient(145deg, var(--accent-500), var(--brand-500));
  color: #fff;
  font-weight: 700;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.username {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.layout-main {
  flex: 1;
  min-height: 0;
  padding-top: 10px;
  overflow: hidden;
}

.emergency-float-btn {
  position: fixed;
  right: 22px;
  bottom: 22px;
  width: 56px;
  height: 56px;
  border: none;
  border-radius: 50%;
  color: #fff;
  background: linear-gradient(140deg, #ef4444, #be123c);
  box-shadow: 0 16px 30px rgba(239, 68, 68, 0.35);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1200;
  transition: all var(--motion-fast) ease;
  animation: emergencyPulse 2.2s ease-in-out infinite;
}

.emergency-float-btn:hover {
  transform: translateY(-2px) scale(1.04);
  box-shadow: 0 18px 34px rgba(239, 68, 68, 0.45);
}

.emergency-float-btn .el-icon {
  font-size: 24px;
}

@keyframes emergencyPulse {
  0%,
  100% {
    box-shadow: 0 16px 30px rgba(239, 68, 68, 0.35);
  }

  50% {
    box-shadow: 0 16px 30px rgba(239, 68, 68, 0.55);
  }
}

@media (max-width: 1024px) {
  .emotion-status {
    display: none;
  }

  .header-content {
    min-height: 66px;
  }
}

@media (max-width: 768px) {
  .layout-header {
    padding: 8px 10px 0;
  }

  .header-content {
    border-radius: 16px;
    padding: 8px 10px;
    gap: 8px;
    flex-wrap: wrap;
  }

  .brand-copy p,
  .username,
  .emotion-status {
    display: none;
  }

  .header-left {
    min-width: auto;
  }

  .logo-mark {
    width: 36px;
    height: 36px;
    border-radius: 12px;
  }

  .brand-copy h1 {
    font-size: 16px;
  }

  .header-right {
    margin-left: auto;
  }

  .header-nav {
    order: 3;
    width: 100%;
    padding-top: 2px;
    gap: 4px;
  }

  .nav-btn {
    padding: 7px 12px;
    font-size: 12px;
  }

  .emergency-float-btn {
    right: 14px;
    bottom: 14px;
    width: 50px;
    height: 50px;
  }
}

@media (max-width: 414px) {
  .header-content {
    padding: 8px;
  }

  .brand-copy h1 {
    font-size: 15px;
  }

  .header-nav {
    gap: 6px;
    justify-content: flex-start;
  }

  .nav-btn {
    padding: 6px 10px;
    font-size: 11px;
  }

  .user-menu-trigger {
    padding: 6px 8px;
  }
}
</style>
