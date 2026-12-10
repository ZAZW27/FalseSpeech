<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { brand } from '@/assets/data/site'
import { appLinks } from '@/assets/data/appNavigation'
import { useI18n } from '@/assets/js/i18n'
import { capitalize, formatDuration, getInitials, toPercent } from '@/assets/js/format'
import Icon from '@/components/ui/icons/Icon.vue'
import PlanTag from '@/components/ui/badges/PlanTag.vue'
import LanguageToggle from '@/components/ui/buttons/LanguageToggle.vue'
import ConfidenceBar from '@/components/ui/charts/ConfidenceBar.vue'
import LogoutConfirmPopover from '@/components/ui/modals/LogoutConfirmPopover.vue'

const ANDROID_APK_URL =
  import.meta.env.VITE_ANDROID_APK_URL ||
  'https://github.com/ZAZW27/FalseSpeechMobile/releases/latest/download/FalseSpeech.apk'
const ANDROID_DEEP_LINK = 'falsespeech://open'
const ANDROID_TIERS = new Set(['pro_max', 'lifetime'])

const props = defineProps({
  user: { type: Object, default: null },
})

const emit = defineEmits(['navigate', 'logout'])
const router = useRouter()
const { t } = useI18n()

const logoutMenuOpen = ref(false)
const canUseAndroidApp = computed(() =>
  ANDROID_TIERS.has(String(props.user?.tier ?? '').toLowerCase()),
)
const isAndroidDevice = () =>
  typeof navigator !== 'undefined' && /android/i.test(navigator.userAgent || '')

const handleAndroidAppClick = () => {
  emit('navigate')
  if (!canUseAndroidApp.value) {
    router.push({ path: '/plan', query: { tier: 'pro-max' } })
    return
  }

  if (isAndroidDevice()) {
    let appOpened = false
    const onVisibility = () => {
      if (document.hidden) appOpened = true
    }
    document.addEventListener('visibilitychange', onVisibility, { once: true })
    window.location.href = ANDROID_DEEP_LINK
    setTimeout(() => {
      document.removeEventListener('visibilitychange', onVisibility)
      if (!appOpened && !document.hidden) {
        window.location.href = ANDROID_APK_URL
      }
    }, 1200)
    return
  }

  const link = document.createElement('a')
  link.href = ANDROID_APK_URL
  link.download = 'FalseSpeech.apk'
  link.rel = 'noopener noreferrer'
  document.body.appendChild(link)
  link.click()
  link.remove()
}

const toggleLogoutMenu = () => {
  logoutMenuOpen.value = !logoutMenuOpen.value
}

const confirmLogout = () => {
  logoutMenuOpen.value = false
  emit('logout')
}

const TIER_LABELS = {
  free: 'Free',
  pro: 'Pro',
  pro_max: 'Pro Max',
  lifetime: 'Lifetime',
}
const planLabel = computed(() => {
  const raw = String(props.user?.tier ?? '')
  const formatted = TIER_LABELS[raw] ?? capitalize(raw.replace(/_/g, ' '))
  return t('sidebar.planLabel', { tier: formatted })
})
const balanceLabel = computed(
  () => `Rp${new Intl.NumberFormat('id-ID').format(Number(props.user?.balance) || 0)}`,
)
const usedLabel = computed(() => formatDuration(props.user?.quota_used))
const limitLabel = computed(() => formatDuration(props.user?.quota_limit))
const percent = computed(() => toPercent(props.user?.quota_used, props.user?.quota_limit))
</script>

<template>
  <div class="flex h-full flex-col px-5 py-7">
    <div class="flex items-center justify-between gap-2 px-1">
      <RouterLink
        to="/"
        class="flex items-center gap-2 text-lg font-extrabold text-white transition hover:text-brand-green"
        @click="$emit('navigate')"
      >
        <Icon name="logo" :size="30" />
        <span>{{ brand.name }}</span>
      </RouterLink>
      <LanguageToggle compact />
    </div>

    <nav class="mt-7 flex flex-col gap-1.5" aria-label="App navigation">
      <RouterLink
        v-for="link in appLinks"
        :key="link.to"
        :to="link.to"
        class="flex h-11 items-center gap-3 rounded-xl border border-transparent px-4 text-[15px] font-semibold text-slate-200 transition-all duration-200 hover:border-white/15 hover:bg-white/[0.07] hover:text-white"
        active-class="!border-brand-green/50 !bg-brand-green/12 !text-white shadow-[0_4px_16px_rgba(183,216,148,0.12)]"
        @click="$emit('navigate')"
      >
        <Icon :name="link.icon" :size="19" />
        {{ link.label }}
      </RouterLink>
    </nav>

    <div class="mt-auto flex flex-col gap-4 pt-6">
      <!-- Polished High-Contrast Android App Download Card -->
      <div
        class="relative overflow-hidden rounded-2xl border border-brand-green/35 bg-gradient-to-b from-[#344059] via-[#2a3347] to-[#202734] p-4 text-center shadow-[0_12px_28px_rgba(0,0,0,0.3)] transition-colors duration-200 hover:border-brand-green/60"
      >
        <span
          class="pointer-events-none absolute -right-8 -top-8 size-24 rounded-full bg-brand-green/15 blur-2xl"
          aria-hidden="true"
        />

        <div
          class="relative mx-auto flex size-11 items-center justify-center rounded-xl border border-brand-green/50 bg-back-prime shadow-[0_4px_14px_rgba(0,0,0,0.35)]"
        >
          <svg viewBox="0 0 64 64" class="size-9" fill="none" aria-hidden="true">
            <rect width="64" height="64" rx="14" fill="#202734" />
            <g transform="translate(10 10) scale(1.375)">
              <path
                d="M7 14C7 12.8954 6.10457 12 5 12C3.89543 12 3 12.8954 3 14V18C3 19.1046 3.89543 20 5 20C6.10457 20 7 19.1046 7 18V14Z"
                fill="#B7D894"
              />
              <path
                d="M14 8C14 6.89543 13.1046 6 12 6C10.8954 6 10 6.89543 10 8V24C10 25.1046 10.8954 26 12 26C13.1046 26 14 25.1046 14 24V8Z"
                fill="#B7D894"
              />
              <path
                d="M21 11C21 9.89543 20.1046 9 19 9C17.8954 9 17 9.89543 17 11V21C17 22.1046 17.8954 23 19 23C20.1046 23 21 22.1046 21 21V11Z"
                fill="#B7D894"
              />
              <path
                d="M28 5C28 3.89543 27.1046 3 26 3C24.8954 3 24 3.89543 24 5V27C24 28.1046 24.8954 29 26 29C27.1046 29 28 28.1046 28 27V5Z"
                fill="#B7D894"
              />
            </g>
          </svg>
        </div>

        <p class="relative mt-2.5 text-[13px] font-extrabold tracking-tight text-white">
          {{ t('sidebar.mobileTitle') }}
        </p>
        <p class="relative mt-1.5 text-xs font-medium leading-relaxed text-slate-100">
          {{ t('sidebar.mobileDesc') }}
        </p>

        <button
          type="button"
          class="relative mt-3.5 flex w-full cursor-pointer items-center justify-center gap-1.5 whitespace-nowrap rounded-xl bg-gradient-to-r from-[#E0F8C7] via-[#c5e5a2] to-[#B7D894] px-3 py-2.5 text-xs font-extrabold text-back-prime shadow-[0_6px_18px_rgba(183,216,148,0.28)] transition-all duration-200 hover:-translate-y-0.5 hover:brightness-108 hover:shadow-[0_10px_24px_rgba(183,216,148,0.46)] active:translate-y-0"
          @click="handleAndroidAppClick"
        >
          <Icon name="download" :size="13" class="text-back-prime" />
          <span>
            {{ canUseAndroidApp ? t('sidebar.downloadAndroid') : t('sidebar.proMaxRequired') }}
          </span>
        </button>
      </div>

      <!-- Active Plan & Balance Summary Card -->
      <div
        v-if="user"
        class="rounded-2xl border border-white/15 bg-back-secondary/50 p-4 shadow-[0_10px_24px_rgba(0,0,0,0.22)]"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="text-sm font-bold text-white">{{ planLabel }}</span>
          <PlanTag :label="t('common.active')" />
        </div>
        <div class="mt-3 flex items-center justify-between border-b border-white/15 pb-2.5 text-xs">
          <span class="font-medium text-slate-200">{{ t('sidebar.balance') }}</span>
          <span class="font-extrabold text-brand-green">{{ balanceLabel }}</span>
        </div>
        <div class="mt-2.5 flex items-center justify-between text-xs">
          <span class="font-medium text-slate-200">{{ t('sidebar.today') }}</span>
          <span class="font-bold tabular-nums text-white">{{ usedLabel }} / {{ limitLabel }}</span>
        </div>
        <ConfidenceBar :value="percent" tone="lime" class="mt-2.5" />
      </div>

      <div
        v-else
        class="flex flex-col gap-3 rounded-2xl border border-white/15 bg-back-secondary/30 p-5"
      >
        <div class="flex items-center justify-between">
          <div class="skeleton-shimmer h-4 w-24 rounded-md" />
          <div class="skeleton-shimmer h-5 w-14 rounded-full" />
        </div>
        <div class="skeleton-shimmer h-3.5 w-full rounded-md" />
        <div class="skeleton-shimmer h-2.5 w-full rounded-full" />
      </div>

      <div class="relative">
        <LogoutConfirmPopover
          :open="logoutMenuOpen"
          position-class="bottom-full left-0 right-0 mb-2"
          @cancel="logoutMenuOpen = false"
          @confirm="confirmLogout"
        />

        <div v-if="user" class="flex items-center gap-3 px-1">
          <RouterLink
            to="/profile"
            class="flex size-10 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-back-secondary to-brand-green text-sm font-extrabold text-white shadow-xs transition hover:scale-105"
            @click="$emit('navigate')"
          >
            {{ getInitials(user.name) }}
          </RouterLink>
          <div class="min-w-0">
            <RouterLink
              to="/profile"
              class="block truncate text-sm font-bold text-white transition hover:text-brand-green"
              @click="$emit('navigate')"
            >
              {{ user.name }}
            </RouterLink>
            <button
              type="button"
              class="inline-flex cursor-pointer items-center gap-1.5 text-xs font-semibold text-slate-200 transition hover:text-brand-green"
              :aria-expanded="logoutMenuOpen"
              @click="toggleLogoutMenu"
            >
              <Icon name="logout" :size="12" />
              {{ t('nav.logout') }}
            </button>
          </div>
        </div>

        <button
          v-else
          type="button"
          class="flex h-11 w-full cursor-pointer items-center justify-center gap-2 rounded-xl border border-white/20 bg-white/[0.06] px-4 text-sm font-semibold text-slate-100 transition hover:border-brand-green/60 hover:bg-white/12 hover:text-white"
          :aria-expanded="logoutMenuOpen"
          @click="toggleLogoutMenu"
        >
          <Icon name="logout" :size="14" />
          {{ t('nav.logout') }}
        </button>
      </div>
    </div>
  </div>
</template>
