<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { brand } from '@/assets/data/site'
import { navLinks } from '@/assets/data/navigation'
import { clearToken, getToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { useScrollPosition } from '@/assets/js/useScrollPosition'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import IconButton from '@/components/ui/buttons/IconButton.vue'
import LanguageToggle from '@/components/ui/buttons/LanguageToggle.vue'
import Icon from '@/components/ui/icons/Icon.vue'
import LogoutConfirmPopover from '@/components/ui/modals/LogoutConfirmPopover.vue'

const emit = defineEmits(['open-menu'])

const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const { isScrolled } = useScrollPosition()
const logoutConfirmOpen = ref(false)

const solid = computed(() => isScrolled.value || route.name === 'detail')

const isLoggedIn = computed(() => {
  void route.fullPath
  return Boolean(getToken())
})

const confirmLogout = () => {
  logoutConfirmOpen.value = false
  try {
    localStorage.removeItem('fs_cache_user')
  } catch {}
  clearToken()
  router.replace('/login')
}

watch(
  () => route.fullPath,
  () => {
    logoutConfirmOpen.value = false
  },
)
</script>

<template>
  <header
    :class="[
      'fixed inset-x-0 top-0 z-40 transition-colors duration-300',
      solid
        ? 'border-b border-white/10 bg-gradient-to-r from-back-prime/95 via-back-prime/95 to-back-secondary/95 shadow-[0_8px_30px_rgba(0,0,0,0.35)] backdrop-blur-md'
        : 'bg-transparent',
    ]"
  >
    <nav
      class="mx-auto flex h-[72px] w-full max-w-[1440px] items-center justify-between px-6 lg:h-20 lg:px-12 xl:px-20"
      aria-label="Main navigation"
    >
      <div class="flex items-center gap-10">
        <RouterLink
          to="/"
          class="flex items-center gap-2.5 text-lg font-bold text-white transition hover:text-brand-green"
        >
          <Icon name="logo" :size="28" />
          {{ brand.name }}
        </RouterLink>

        <ul class="hidden items-center gap-8 lg:flex">
          <li v-for="link in navLinks" :key="link.to">
            <RouterLink
              :to="link.to"
              class="rounded-lg px-2 py-1 text-sm font-semibold text-slate-100 transition-colors duration-200 hover:bg-white/[0.06] hover:text-brand-green"
              exact-active-class="!text-brand-green"
            >
              {{ link.label }}
            </RouterLink>
          </li>
        </ul>
      </div>

      <!-- Desktop right controls: Language toggle + Auth actions -->
      <div class="hidden items-center gap-4 lg:flex">
        <LanguageToggle />

        <template v-if="isLoggedIn">
          <BaseButton to="/dashboard" size="sm">
            <Icon name="dashboard" :size="16" />{{ t('nav.dashboard') }}
          </BaseButton>
          <div class="relative">
            <BaseButton
              size="sm"
              variant="outlineLight"
              :aria-expanded="logoutConfirmOpen"
              @click="logoutConfirmOpen = !logoutConfirmOpen"
            >
              <Icon name="logout" :size="14" />{{ t('nav.logout') }}
            </BaseButton>
            <LogoutConfirmPopover
              :open="logoutConfirmOpen"
              position-class="top-full right-0 mt-2 w-64"
              @cancel="logoutConfirmOpen = false"
              @confirm="confirmLogout"
            />
          </div>
        </template>
        <template v-else>
          <BaseButton to="/login" size="sm" variant="outlineLight">{{ t('nav.login') }}</BaseButton>
          <BaseButton to="/register" size="sm">{{ t('nav.register') }}</BaseButton>
        </template>
      </div>

      <!-- Mobile right controls: Language toggle + Drawer trigger -->
      <div class="flex items-center gap-2.5 lg:hidden">
        <LanguageToggle compact />
        <IconButton icon="menu" :label="t('common.openMenu')" @click="emit('open-menu')" />
      </div>
    </nav>
  </header>
</template>
