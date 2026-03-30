<template>
  <router-view />
</template>

<script setup>
import { onLaunch, onShow, onHide } from '@dcloudio/uni-app'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()

onLaunch(() => {
  authStore.checkAuth()
})

onShow(() => {})

onHide(() => {})
</script>

<style>
#app {
  min-height: 100vh;
}
</style>
