<template>
  <el-popover placement="bottom-end" width="340" trigger="click">
    <template #reference>
      <el-button
        class="status-trigger"
        :class="`status-${statusLevel}`"
        :icon="Connection"
        text
        :loading="systemStore.loading"
      >
        {{ statusText }}
      </el-button>
    </template>

    <div class="system-status-popover">
      <h4>系统状态</h4>

      <div class="status-item">
        <span class="label">AI 服务</span>
        <el-tag :type="tagType" size="small">{{ tagText }}</el-tag>
      </div>

      <div class="status-item">
        <span class="label">运行模式</span>
        <span class="value">{{ modeLabel }}</span>
      </div>

      <div class="status-item">
        <span class="label">当前模型</span>
        <span class="value">{{ systemStore.currentModel || '未设置' }}</span>
      </div>

      <div v-if="systemStore.aiError" class="status-error">
        {{ systemStore.aiError }}
      </div>

      <el-divider />

      <div class="models-section">
        <h5>可用模型</h5>
        <div v-if="systemStore.availableModels.length === 0" class="no-models">
          暂未检测到可用模型
        </div>
        <div v-else class="models-list">
          <div
            v-for="model in systemStore.availableModels"
            :key="model.name"
            :class="['model-item', { active: model.name === systemStore.currentModel }]"
          >
            <span class="model-name">{{ model.name }}</span>
            <el-tag :type="model.name === systemStore.currentModel ? 'success' : 'info'" size="small">
              {{ model.name === systemStore.currentModel ? '当前' : '可用' }}
            </el-tag>
          </div>
        </div>
      </div>

      <el-divider />

      <div class="actions">
        <el-button type="primary" size="small" :loading="systemStore.loading" @click="handleRefresh">
          刷新状态
        </el-button>
      </div>
    </div>
  </el-popover>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { Connection } from '@element-plus/icons-vue'
import { useSystemStore } from '@/stores/system'

const systemStore = useSystemStore()

const statusLevel = computed(() => {
  if (!systemStore.aiConfigured) return 'warning'
  return systemStore.aiAvailable ? 'success' : 'danger'
})

const statusText = computed(() => {
  if (!systemStore.aiConfigured) return 'AI 未配置'
  return systemStore.aiAvailable ? 'AI 在线' : 'AI 异常'
})

const tagType = computed(() => {
  if (!systemStore.aiConfigured) return 'warning'
  return systemStore.aiAvailable ? 'success' : 'danger'
})

const tagText = computed(() => {
  if (!systemStore.aiConfigured) return '未配置'
  return systemStore.aiAvailable ? '运行正常' : '不可用'
})

const modeLabel = computed(() => {
  if (!systemStore.aiMode) return '未知'
  return systemStore.aiMode === 'external' ? '外部模型' : '本地模型'
})

const handleRefresh = async () => {
  await systemStore.checkSystemHealth()
}

onMounted(() => {
  systemStore.checkSystemHealth()
})
</script>

<style scoped lang="scss">
.status-trigger {
  border-radius: 999px;
  padding: 8px 12px;
  font-weight: 600;
  color: var(--text-secondary);
  transition: all var(--motion-fast) ease;
}

.status-success {
  color: #047857;
  background: rgba(16, 185, 129, 0.1);
}

.status-warning {
  color: #b45309;
  background: rgba(245, 158, 11, 0.12);
}

.status-danger {
  color: #b91c1c;
  background: rgba(239, 68, 68, 0.12);
}

.system-status-popover {
  h4 {
    margin: 0 0 14px;
    color: var(--text-primary);
    font-size: 16px;
  }

  h5 {
    margin: 0 0 10px;
    color: var(--text-secondary);
    font-size: 13px;
  }
}

.status-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;

  .label {
    color: var(--text-light);
    font-size: 13px;
  }

  .value {
    color: var(--text-primary);
    font-weight: 600;
    font-size: 13px;
  }
}

.status-error {
  margin-top: 8px;
  padding: 8px 10px;
  border-radius: 10px;
  font-size: 12px;
  line-height: 1.4;
  color: #b91c1c;
  background: #fef2f2;
  border: 1px solid #fecaca;
}

.no-models {
  text-align: center;
  color: var(--text-light);
  font-size: 13px;
  padding: 8px 0;
}

.models-list {
  max-height: 200px;
  overflow-y: auto;
}

.model-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  margin-bottom: 8px;
  border-radius: 10px;
  border: 1px solid var(--border-color);
  transition: all var(--motion-fast) ease;
}

.model-item:hover {
  border-color: rgba(15, 118, 110, 0.35);
  background: #f8fcfb;
}

.model-item.active {
  border-color: rgba(15, 118, 110, 0.55);
  background: rgba(15, 118, 110, 0.07);
}

.model-name {
  font-size: 13px;
  color: var(--text-primary);
  font-weight: 600;
}

.actions {
  display: flex;
  justify-content: flex-end;
}
</style>
