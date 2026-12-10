<script setup>
import { computed, onBeforeUnmount, onMounted, provide, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { brand } from '@/assets/data/site'
import { authFetch, clearToken, getToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { useBodyScrollLock } from '@/assets/js/useBodyScrollLock'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import IconButton from '@/components/ui/buttons/IconButton.vue'
import LanguageToggle from '@/components/ui/buttons/LanguageToggle.vue'
import Icon from '@/components/ui/icons/Icon.vue'
import PageSkeleton from '@/components/ui/skeletons/PageSkeleton.vue'

defineProps({
  title: { type: String, default: '' },
  subtitle: { type: String, default: '' },
})

const route = useRoute()
const router = useRouter()
const { t } = useI18n()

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
      logout()
      return
    }
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`)

    const fresh = await response.json()
    user.value = fresh
    try {
      localStorage.setItem(USER_CACHE_KEY, JSON.stringify(fresh))
    } catch {}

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
      errorMessage.value = t('layout.accountLoadError')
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

const updateQuota = (used, limit) => {
  if (!user.value) return
  user.value.quota_used = used
  if (limit != null) user.value.quota_limit = limit
}

const updateAppUser = (patch) => {
  if (!patch) return
  user.value = user.value ? { ...user.value, ...patch } : patch
  try {
    localStorage.setItem(USER_CACHE_KEY, JSON.stringify(user.value))
  } catch {}
}

provide('appUser', user)
provide('updateQuota', updateQuota)
provide('updateAppUser', updateAppUser)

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
  <div class="min-h-screen overflow-x-clip bg-back-prime text-white lg:pl-[268px]">
    <!-- Desktop sidebar -->
    <aside class="fixed inset-y-0 left-0 z-30 hidden w-[268px] border-r border-white/15 bg-back-prime lg:block">
      <AppSidebar :user="user" @logout="logout" />
    </aside>

    <!-- Mobile navbar -->
    <header
      class="sticky top-0 z-30 flex h-[72px] items-center justify-between border-b border-white/15 bg-back-prime/95 px-5 backdrop-blur lg:hidden"
    >
      <RouterLink to="/" class="flex items-center gap-2.5 text-lg font-bold text-white">
        <Icon name="logo" :size="28" />
        {{ brand.name }}
      </RouterLink>
      <div class="flex items-center gap-2.5">
        <LanguageToggle compact />
        <IconButton icon="menu" :label="t('common.openMenu')" @click="drawerOpen = true" />
      </div>
    </header>

    <!-- Mobile drawer -->
    <Teleport to="body">
      <div
        v-if="drawerOpen"
        class="fixed inset-0 z-50 lg:hidden"
        role="dialog"
        aria-modal="true"
        :aria-label="t('common.menu')"
      >
        <div class="absolute inset-0 animate-fade-in bg-black/70 backdrop-blur-sm" @click="drawerOpen = false" />
        <aside
          class="absolute inset-y-0 left-0 w-[284px] max-w-[85vw] animate-fade-in border-r border-white/15 bg-back-prime shadow-[20px_0_60px_rgba(0,0,0,0.55)]"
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
              <h1 class="text-3xl font-extrabold tracking-tight text-white lg:text-[32px]">{{ title }}</h1>
              <p v-if="subtitle" class="mt-1.5 text-sm font-medium text-slate-200">{{ subtitle }}</p>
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
        <p class="text-slate-200">{{ errorMessage }}</p>
        <BaseButton class="mt-6" @click="loadUser">{{ t('common.tryAgain') }}</BaseButton>
      </div>

      <!-- Loading wireframe shimmer -->
      <PageSkeleton v-else-if="isLoading" :variant="skeletonVariant" />
    </main>
  </div>
</template>
