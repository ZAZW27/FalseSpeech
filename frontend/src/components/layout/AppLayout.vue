<script setup>
import { computed, onBeforeUnmount, onMounted, provide, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { brand } from '@/assets/data/site'
import { authFetch, clearToken, getToken } from '@/assets/js/api'
import { useBodyScrollLock } from '@/assets/js/useBodyScrollLock'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import IconButton from '@/components/ui/buttons/IconButton.vue'
import Icon from '@/components/ui/icons/Icon.vue'
import PageSkeleton from '@/components/ui/skeletons/PageSkeleton.vue'

// Default topbar text. Pages can replace it with the "topbar" slot.
defineProps({
  title: { type: String, default: '' },
  subtitle: { type: String, default: '' },
})

const route = useRoute()
const router = useRouter()

const skeletonVariant = computed(() => {
  const path = route.path || ''
  if (path.startsWith('/history')) return 'history'
  if (path.startsWith('/plan')) return 'plan'
  if (path.startsWith('/profile')) return 'profile'
  if (path.startsWith('/dashboard')) return 'dashboard'
  return 'default'
})

const USER_CACHE_KEY = 'fs_cache_user'
const readCachedUser = () => {
  try {
    const raw = localStorage.getItem(USER_CACHE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

// GET /api/users/me -> { name, tier, quota_used, quota_limit, balance }
const cachedInitial = getToken() ? readCachedUser() : null
const user = ref(cachedInitial)
const isLoading = ref(!cachedInitial)
const errorMessage = ref('')
const drawerOpen = ref(false)

const logout = () => {
  drawerOpen.value = false
  try {
    localStorage.removeItem(USER_CACHE_KEY)
  } catch {}
  clearToken()
  router.replace('/login')
}

const loadUser = async () => {
  if (!getToken()) {
    router.replace('/login')
    return
  }

  if (!user.value) isLoading.value = true
  errorMessage.value = ''

  try {
    const response = await authFetch('/api/users/me')

    if (response.status === 401) {
      // Expired or invalid token.
      logout()
      return
    }
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`)

    const fresh = await response.json()
    user.value = fresh
    try {
      localStorage.setItem(USER_CACHE_KEY, JSON.stringify(fresh))
    } catch {}

    // Automatically sync any pending Midtrans orders (covers mobile/desktop return if Midtrans callback URL didn't load)
    const hasPendingFlag = (() => {
      try {
        return localStorage.getItem('fs_pending_payment') === '1'
      } catch {
        return false
      }
    })()
    if (hasPendingFlag || (route.path || '').startsWith('/plan') || (route.path || '').startsWith('/dashboard')) {
      syncPendingPayments()
    }
  } catch {
    if (!user.value) {
      errorMessage.value = 'We could not load your account. Please check your connection and try again.'
    }
  } finally {
    isLoading.value = false
  }
}

let syncingPayments = false
const syncPendingPayments = async () => {
  if (syncingPayments || !getToken()) return
  syncingPayments = true
  try {
    const syncRes = await authFetch('/api/payment/sync', { method: 'POST' })
    if (!syncRes.ok) return
    const data = await syncRes.json()
    if (data?.user) {
      user.value = data.user
      try {
        localStorage.setItem(USER_CACHE_KEY, JSON.stringify(data.user))
      } catch {}
    }
    if (data?.synced > 0) {
      try {
        localStorage.removeItem('fs_pending_payment')
      } catch {}
    }
  } catch {
    // Non-blocking background sync
  } finally {
    syncingPayments = false
  }
}

const onVisibilityChange = () => {
  if (document.visibilityState === 'visible') {
    syncPendingPayments()
  }
}

// Called by pages when the live stream reports new quota numbers.
const updateQuota = (used, limit) => {
  if (!user.value) return
  user.value.quota_used = used
  if (limit != null) user.value.quota_limit = limit
}

// Child components can inject these instead of using the slot props.
provide('appUser', user)
provide('updateQuota', updateQuota)

useBodyScrollLock(drawerOpen)
onMounted(() => {
  loadUser()
  document.addEventListener('visibilitychange', onVisibilityChange)
})
onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', onVisibilityChange)
})
</script>

<template>
  <div class="min-h-screen overflow-x-clip bg-back-prime text-white lg:pl-[260px]">
    <!-- Desktop sidebar -->
    <aside class="fixed inset-y-0 left-0 z-30 hidden w-[260px] border-r border-back-secondary bg-back-prime lg:block">
      <AppSidebar :user="user" @logout="logout" />
    </aside>

    <!-- Mobile navbar -->
    <header
      class="sticky top-0 z-30 flex h-[72px] items-center justify-between border-b border-back-secondary bg-back-prime/90 px-5 backdrop-blur lg:hidden"
    >
      <RouterLink to="/" class="flex items-center gap-2.5 text-lg font-bold">
        <Icon name="logo" :size="28" />
        {{ brand.name }}
      </RouterLink>
      <IconButton icon="menu" label="Open menu" @click="drawerOpen = true" />
    </header>

    <!-- Mobile drawer -->
    <Teleport to="body">
      <div v-if="drawerOpen" class="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Menu">
        <div class="absolute inset-0 animate-fade-in bg-back-prime/70 backdrop-blur-sm" @click="drawerOpen = false" />
        <aside
          class="absolute inset-y-0 left-0 w-[280px] max-w-[85vw] animate-fade-in border-r border-back-secondary bg-back-prime shadow-[20px_0_60px_rgba(0,0,0,0.5)]"
        >
          <AppSidebar :user="user" @navigate="drawerOpen = false" @logout="logout" />
        </aside>
      </div>
    </Teleport>

    <main class="mx-auto w-full min-w-0 max-w-[1180px] px-5 pb-12 pt-6 lg:px-10 lg:pt-9">
      <!-- Loaded -->
      <template v-if="user">
        <div class="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div>
            <slot name="topbar" :user="user">
              <h1 class="text-3xl font-extrabold tracking-tight lg:text-[32px]">{{ title }}</h1>
              <p v-if="subtitle" class="mt-1.5 text-sm text-secondary/70">{{ subtitle }}</p>
            </slot>
          </div>
          <slot name="actions" :user="user" />
        </div>

        <div class="mt-8">
          <slot :user="user" :update-quota="updateQuota" :refresh="loadUser" />
        </div>
      </template>

      <!-- Error -->
      <div v-else-if="errorMessage" class="mx-auto mt-24 max-w-[420px] text-center" role="alert">
        <p class="text-secondary/70">{{ errorMessage }}</p>
        <BaseButton class="mt-6" @click="loadUser">Try again</BaseButton>
      </div>

      <!-- Loading wireframe shimmer -->
      <PageSkeleton v-else-if="isLoading" :variant="skeletonVariant" />
    </main>
  </div>
</template>
