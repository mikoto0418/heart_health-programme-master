import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getSystemHealth, getAvailableModels } from '@/api/system'

export const useSystemStore = defineStore('system', () => {
  const aiAvailable = ref(false)
  const aiConfigured = ref(false)
  const aiError = ref('')
  const ollamaAvailable = ref(false)
  const availableModels = ref([])
  const currentModel = ref('')
  const loading = ref(false)
  const aiMode = ref('external')
  const providerName = ref('siliconflow')

  const checkSystemHealth = async () => {
    loading.value = true
    try {
      const data = await getSystemHealth({ probe: 1 })
      aiMode.value = data.ai_mode
      providerName.value = data.provider_name
      aiConfigured.value = !!data.ai_configured
      aiAvailable.value = typeof data.ai_available === 'boolean'
        ? data.ai_available
        : !!data.ollama_available
      aiError.value = data.ai_error || ''
      ollamaAvailable.value = !!data.ollama_available
      availableModels.value = data.available_models || []
      currentModel.value = data.current_model
      return { success: true }
    } catch (error) {
      console.error('检查系统状态失败', error)
      aiAvailable.value = false
      aiError.value = error?.response?.data?.error || error?.message || '系统探测失败'
    } finally {
      loading.value = false
    }
    return { success: false }
  }

  const fetchAvailableModels = async () => {
    const data = await getAvailableModels()
    availableModels.value = data.models || []
    return availableModels.value
  }

  return {
    ollamaAvailable,
    aiAvailable,
    aiConfigured,
    aiError,
    availableModels,
    currentModel,
    aiMode,
    providerName,
    loading,
    checkSystemHealth,
    fetchAvailableModels
  }
})
