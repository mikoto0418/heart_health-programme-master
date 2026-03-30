<template>
  <div class="login-page">
    <div class="backdrop-shape shape-1" />
    <div class="backdrop-shape shape-2" />

    <div class="login-shell fade-in">
      <section class="hero-pane">
        <div class="hero-badge">
          <el-icon><Opportunity /></el-icon>
          <span>校园心理健康支持平台</span>
        </div>
        <h1>心晴港湾</h1>
        <p>更轻松的表达入口，更稳定的情绪支持，更及时的风险响应。</p>

        <div class="feature-list">
          <div class="feature-item">
            <el-icon><CircleCheckFilled /></el-icon>
            <span>AI 实时情绪陪伴与应答</span>
          </div>
          <div class="feature-item">
            <el-icon><CircleCheckFilled /></el-icon>
            <span>面向师生的知识库与干预建议</span>
          </div>
          <div class="feature-item">
            <el-icon><CircleCheckFilled /></el-icon>
            <span>紧急求助链路与后台洞察联动</span>
          </div>
        </div>
      </section>

      <section class="form-pane">
        <header class="form-header">
          <h2>账号访问</h2>
          <p>请输入学号和密码，或创建新账号。</p>
        </header>

        <el-tabs v-model="activeTab" class="login-tabs" stretch>
          <el-tab-pane name="login" label="登录">
            <el-form ref="loginFormRef" :model="loginForm" :rules="loginRules" class="login-form">
              <el-form-item prop="studentId">
                <el-input
                  v-model="loginForm.studentId"
                  placeholder="请输入学号"
                  size="large"
                  :prefix-icon="User"
                />
              </el-form-item>

              <el-form-item prop="password">
                <el-input
                  v-model="loginForm.password"
                  type="password"
                  placeholder="请输入密码"
                  size="large"
                  :prefix-icon="Lock"
                  show-password
                />
              </el-form-item>

              <el-form-item>
                <el-button
                  type="primary"
                  size="large"
                  :loading="loading"
                  @click="handleLogin"
                  class="action-btn"
                >
                  登录系统
                </el-button>
              </el-form-item>
            </el-form>
          </el-tab-pane>

          <el-tab-pane name="register" label="注册">
            <el-form ref="registerFormRef" :model="registerForm" :rules="registerRules" class="register-form">
              <el-form-item prop="studentId">
                <el-input
                  v-model="registerForm.studentId"
                  placeholder="请输入学号"
                  size="large"
                  :prefix-icon="User"
                />
              </el-form-item>

              <el-form-item prop="username">
                <el-input
                  v-model="registerForm.username"
                  placeholder="请输入用户名"
                  size="large"
                  :prefix-icon="UserFilled"
                />
              </el-form-item>

              <el-form-item prop="password">
                <el-input
                  v-model="registerForm.password"
                  type="password"
                  placeholder="请设置密码"
                  size="large"
                  :prefix-icon="Lock"
                  show-password
                />
              </el-form-item>

              <el-form-item prop="emergencyContact">
                <el-input
                  v-model="registerForm.emergencyContact"
                  placeholder="紧急联系人电话（选填）"
                  size="large"
                  :prefix-icon="Phone"
                />
              </el-form-item>

              <el-form-item>
                <el-button
                  type="success"
                  size="large"
                  :loading="loading"
                  @click="handleRegister"
                  class="action-btn"
                >
                  创建账号
                </el-button>
              </el-form-item>
            </el-form>
          </el-tab-pane>
        </el-tabs>
      </section>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  CircleCheckFilled,
  Lock,
  Opportunity,
  Phone,
  User,
  UserFilled
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const props = defineProps({
  initialTab: {
    type: String,
    default: 'login'
  }
})

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const activeTab = ref(props.initialTab === 'register' ? 'register' : 'login')
const loading = ref(false)

const loginFormRef = ref()
const registerFormRef = ref()

const loginForm = reactive({
  studentId: '',
  password: ''
})

const registerForm = reactive({
  studentId: '',
  username: '',
  password: '',
  emergencyContact: ''
})

onMounted(() => {
  const queryTab = route.query?.tab
  if (queryTab === 'login' || queryTab === 'register') {
    activeTab.value = queryTab
  }
})

const loginRules = {
  studentId: [{ required: true, message: '请输入学号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少 6 位', trigger: 'blur' }
  ]
}

const registerRules = {
  studentId: [{ required: true, message: '请输入学号', trigger: 'blur' }],
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [
    { required: true, message: '请设置密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少 6 位', trigger: 'blur' }
  ]
}

const handleLogin = async () => {
  if (!loginFormRef.value) return

  try {
    await loginFormRef.value.validate()
    loading.value = true

    const result = await authStore.login(loginForm)

    if (result.success) {
      ElMessage.success('登录成功')
      const role = authStore.userInfo?.role
      router.push(role === 'admin' ? '/admin' : '/chat')
      return
    }

    ElMessage.error(result.message)
  } catch {
    // 表单校验失败时不提示
  } finally {
    loading.value = false
  }
}

const handleRegister = async () => {
  if (!registerFormRef.value) return

  try {
    await registerFormRef.value.validate()
    loading.value = true

    const result = await authStore.register(registerForm)

    if (result.success) {
      ElMessage.success('注册成功，请登录')
      activeTab.value = 'login'
      registerFormRef.value.resetFields()
      return
    }

    ElMessage.error(result.message)
  } catch {
    // 表单校验失败时不提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.login-page {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  overflow: hidden;
  background:
    radial-gradient(circle at 15% 10%, rgba(15, 118, 110, 0.2), transparent 40%),
    radial-gradient(circle at 85% 90%, rgba(37, 99, 235, 0.16), transparent 42%),
    linear-gradient(160deg, #f2f8f8, #eef4ff 55%, #f0fbf9);
}

.backdrop-shape {
  position: absolute;
  border-radius: 50%;
  filter: blur(8px);
  opacity: 0.75;
  pointer-events: none;
}

.shape-1 {
  width: 260px;
  height: 260px;
  top: -120px;
  left: -70px;
  background: rgba(15, 118, 110, 0.22);
}

.shape-2 {
  width: 340px;
  height: 340px;
  right: -130px;
  bottom: -120px;
  background: rgba(37, 99, 235, 0.2);
}

.login-shell {
  position: relative;
  z-index: 1;
  width: min(1040px, 100%);
  border-radius: 28px;
  border: 1px solid rgba(255, 255, 255, 0.48);
  background: rgba(255, 255, 255, 0.9);
  box-shadow: var(--shadow-lg);
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  overflow: hidden;
}

.hero-pane {
  padding: 44px 44px 42px;
  background:
    radial-gradient(circle at 0 0, rgba(15, 118, 110, 0.22), transparent 48%),
    linear-gradient(155deg, #0b5f59, #0f766e 46%, #0d9488);
  color: #ecfeff;
}

.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.4);
  background: rgba(255, 255, 255, 0.12);
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 600;
}

.hero-pane h1 {
  margin: 18px 0 0;
  font-size: 38px;
  line-height: 1.1;
}

.hero-pane p {
  margin: 14px 0 0;
  color: rgba(236, 254, 255, 0.88);
  line-height: 1.75;
  font-size: 15px;
}

.feature-list {
  margin-top: 28px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feature-item {
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.14);
  padding: 11px 12px;
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
}

.feature-item .el-icon {
  color: #86efac;
  font-size: 18px;
}

.form-pane {
  padding: 38px 34px 30px;
  background: linear-gradient(180deg, #fdfefe 0%, #f7fbfa 100%);
}

.form-header h2 {
  margin: 0;
  font-size: 28px;
  color: var(--text-primary);
}

.form-header p {
  margin: 8px 0 0;
  color: var(--text-light);
  font-size: 14px;
}

.login-tabs {
  margin-top: 22px;
}

.login-tabs :deep(.el-tabs__header) {
  margin-bottom: 20px;
}

.login-tabs :deep(.el-tabs__item) {
  font-weight: 600;
  font-size: 15px;
}

.login-tabs :deep(.el-input__wrapper) {
  border-radius: 12px;
  box-shadow: 0 0 0 1px #d8e4e2 inset;
  padding: 3px 12px;
}

.login-tabs :deep(.el-input__wrapper.is-focus) {
  box-shadow:
    0 0 0 1px rgba(15, 118, 110, 0.45) inset,
    0 0 0 3px rgba(15, 118, 110, 0.15);
}

.login-form .el-form-item,
.register-form .el-form-item {
  margin-bottom: 18px;
}

.action-btn {
  width: 100%;
  border-radius: 12px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

@media (max-width: 960px) {
  .login-shell {
    grid-template-columns: 1fr;
  }

  .hero-pane {
    padding: 28px 24px;
  }

  .hero-pane h1 {
    font-size: 30px;
  }
}

@media (max-width: 640px) {
  .login-page {
    padding: 12px;
  }

  .form-pane {
    padding: 26px 20px 20px;
  }

  .hero-pane p {
    font-size: 14px;
  }
}
</style>
