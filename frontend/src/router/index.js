import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: '/chat'
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/view/Login.vue'),
      meta: { requiresGuest: true }
    },
    {
      path: '/chat',
      name: 'chat',
      component: () => import('@/view/Chat.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/emotion',
      name: 'emotion',
      component: () => import('@/view/Emotion.vue'),
      meta: { requiresAuth: true, requiresAdmin: true }
    },
    {
      path: '/knowledge',
      name: 'knowledge',
      component: () => import('@/view/Knowledge.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/emergency',
      name: 'emergency',
      component: () => import('@/view/Emergency.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/admin',
      name: 'admin',
      component: () => import('@/view/Admin.vue'),
      meta: { requiresAuth: true, requiresAdmin: true }
    }
  ]
})

router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  const role = authStore.userInfo?.role

  if (to.meta.requiresAuth && !authStore.isLoggedIn) {
    next('/login')
  } else if (to.meta.requiresGuest && authStore.isLoggedIn) {
    next('/chat')
  } else if (to.meta.requiresAdmin && role !== 'admin') {
    next('/chat')
  } else {
    next()
  }
})

export default router
