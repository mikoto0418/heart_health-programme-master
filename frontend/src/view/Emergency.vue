<template>
  <MainLayout>
    <div class="emergency-page app-page">
      <div class="page-shell emergency-shell">
        <header class="emergency-header glass-panel">
          <div>
            <h2>紧急求助通道</h2>
            <p>当你出现明显自伤风险或强烈失控感，请优先联系专业热线或身边可信任的人。</p>
          </div>
          <el-tag type="danger" effect="dark">高优先级</el-tag>
        </header>

        <el-alert
          title="紧急提醒"
          type="error"
          description="如有立即危险，请先拨打 120 或联系当地急诊。系统通知不能替代医疗救援。"
          :closable="false"
          show-icon
          class="alert-card"
        />

        <section class="resource-grid">
          <article class="glass-panel resource-card">
            <header class="panel-header">
              <h3>应急热线</h3>
            </header>
            <div class="resource-list">
              <button type="button" class="resource-item">
                <div class="resource-icon">
                  <el-icon><Phone /></el-icon>
                </div>
                <div class="resource-info">
                  <h4>全国心理危机干预热线</h4>
                  <p>24 小时服务</p>
                  <strong>400-161-9995</strong>
                </div>
              </button>

              <button type="button" class="resource-item">
                <div class="resource-icon">
                  <el-icon><Phone /></el-icon>
                </div>
                <div class="resource-info">
                  <h4>北京心理援助热线</h4>
                  <p>24 小时服务</p>
                  <strong>010-82951332</strong>
                </div>
              </button>
            </div>
          </article>

          <article class="glass-panel contact-card">
            <header class="panel-header">
              <h3>通知紧急联系人</h3>
            </header>

            <p class="contact-desc">提交后系统会记录本次事件，并尝试通知紧急联系人与管理员。</p>

            <el-alert
              :title="providerTitle"
              :description="providerDescription"
              :type="providerAlertType"
              :closable="false"
              show-icon
              class="provider-alert"
            />

            <div class="contact-info">
              <span>当前紧急联系人</span>
              <strong>{{ emergencyContact || '未设置紧急联系人' }}</strong>
            </div>

            <el-input
              v-model="helpMessage"
              type="textarea"
              :rows="4"
              maxlength="200"
              show-word-limit
              placeholder="可选：补充你当前的情况，例如“我现在需要立刻联系辅导员”"
            />

            <el-button type="danger" size="large" class="notify-btn" :loading="notifying" @click="notifyEmergencyContact">
              <el-icon><Bell /></el-icon>
              立即通知
            </el-button>
          </article>
        </section>
      </div>
    </div>
  </MainLayout>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { Bell, Phone } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import MainLayout from '@/components/layout/MainLayout.vue'
import { useAuthStore } from '@/stores/auth'
import { notifyEmergency } from '@/api/emergency'

const authStore = useAuthStore()
const emergencyContact = ref('')
const helpMessage = ref('')
const notifying = ref(false)
const providerTitle = ref('通知通道开发中')
const providerDescription = ref(
  '紧急通知 Provider 正在开发中，当前会先记录事件并执行模拟通知，管理员流程可正常处理。'
)
const providerAlertType = ref('warning')

const applyProviderStatus = (provider) => {
  if (!provider || !provider.status) return

  if (provider.status === 'ready') {
    providerTitle.value = '通知通道已启用'
    providerDescription.value = provider.detail || '紧急通知将通过真实 Provider 发送。'
    providerAlertType.value = 'success'
    return
  }

  if (provider.status === 'misconfigured') {
    providerTitle.value = '通知通道待配置'
    providerDescription.value = provider.detail || '通知通道尚未配置完成，系统已记录事件并等待人工跟进。'
    providerAlertType.value = 'warning'
    return
  }

  providerTitle.value = '通知通道开发中'
  providerDescription.value = provider.detail || '当前仅执行模拟通知流程。'
  providerAlertType.value = 'warning'
}

const notifyEmergencyContact = async () => {
  try {
    await ElMessageBox.confirm(
      '确认发起紧急求助通知？系统会记录本次事件并通知相关人员。',
      '确认通知',
      {
        confirmButtonText: '确认',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    notifying.value = true
    const data = await notifyEmergency({
      message: helpMessage.value || '用户在紧急求助页面主动触发通知。'
    })

    applyProviderStatus(data?.result?.provider)
    ElMessage.success(data?.message || '紧急求助已提交')
    helpMessage.value = ''
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') {
      ElMessage.error(error?.response?.data?.error || error?.message || '通知失败')
    }
  } finally {
    notifying.value = false
  }
}

onMounted(() => {
  emergencyContact.value = authStore.user?.emergency_contact || ''
})
</script>

<style scoped lang="scss">
.emergency-page {
  height: 100%;
  overflow-y: auto;
}

.emergency-shell {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.emergency-header {
  padding: 18px;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
}

.emergency-header h2 {
  margin: 0;
  font-size: 30px;
  color: var(--text-primary);
}

.emergency-header p {
  margin: 10px 0 0;
  color: var(--text-secondary);
  max-width: 760px;
  line-height: 1.75;
}

.alert-card {
  border-radius: 14px;
}

.resource-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 12px;
}

.resource-card,
.contact-card {
  padding: 14px;
}

.panel-header h3 {
  margin: 0;
  font-size: 20px;
  color: var(--text-primary);
}

.resource-list {
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.resource-item {
  width: 100%;
  border: 1px solid #f3d3d3;
  border-radius: 14px;
  padding: 12px;
  background: linear-gradient(160deg, #fff, #fff7f7);
  display: flex;
  gap: 12px;
  text-align: left;
  transition: all var(--motion-fast) ease;
}

.resource-item:hover {
  border-color: #fca5a5;
  box-shadow: 0 12px 24px rgba(239, 68, 68, 0.14);
  transform: translateY(-1px);
}

.resource-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  color: #fff;
  background: linear-gradient(135deg, #ef4444, #be123c);
  flex-shrink: 0;
}

.resource-info h4 {
  margin: 0;
  color: var(--text-primary);
  font-size: 16px;
}

.resource-info p {
  margin: 4px 0;
  color: var(--text-light);
  font-size: 13px;
}

.resource-info strong {
  color: #b91c1c;
  letter-spacing: 0.02em;
  font-size: 20px;
}

.contact-desc {
  margin: 10px 0 12px;
  color: var(--text-secondary);
}

.provider-alert {
  margin-bottom: 12px;
}

.contact-info {
  margin-bottom: 12px;
  border-radius: 12px;
  border: 1px dashed #f3b3b3;
  padding: 10px 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: var(--text-secondary);
}

.contact-info strong {
  color: var(--text-primary);
}

.notify-btn {
  width: 100%;
  margin-top: 12px;
  border-radius: 12px;
  font-weight: 700;
}

@media (max-width: 1024px) {
  .resource-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .emergency-header {
    padding: 14px;
  }

  .emergency-header h2 {
    font-size: 24px;
  }
}
</style>
