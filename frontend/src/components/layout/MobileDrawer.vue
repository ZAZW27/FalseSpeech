<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { navLinks } from '@/assets/data/navigation'
import { clearToken, getToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { useBodyScrollLock } from '@/assets/js/useBodyScrollLock'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import LanguageToggle from '@/components/ui/buttons/LanguageToggle.vue'
import Icon from '@/components/ui/icons/Icon.vue'
import LogoutConfirmPopover from '@/components/ui/modals/LogoutConfirmPopover.vue'

const props = defineProps({
  modelValue: { type: Boolean, required: true },
})

const emit = defineEmits(['update:modelValue'])

const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const logoutConfirmOpen = ref(false)

const isLoggedIn = computed(() => {
  void route.fullPath
  void props.modelValue
  return Boolean(getToken())
})

const close = () => {
  logoutConfirmOpen.value = false
  emit('update:modelValue', false)
}

const confirmLogout = () => {
  try {
    localStorage.removeItem('fs_cache_user')
  } catch {}
  clearToken()
  close()
  router.replace('/login')
}

watch(
  () => props.modelValue,
  (open) => {
    if (!open) logoutConfirmOpen.value = false
  },
)

useBodyScrollLock(() => props.modelValue)

let desktopMq = null
const onViewportChange = (e) => {
  if (e.matches && props.modelValue) close()
}

onMounted(() => {
  if (typeof window !== 'undefined' && window.matchMedia) {
    desktopMq = window.matchMedia('(min-width: 1024px)')
    desktopMq.addEventListener?.('change', onViewportChange)
  }
})

onBeforeUnmount(() => {
  desktopMq?.removeEventListener?.('change', onViewportChange)
})
</script>

<template>
  <Teleport to="body">
    <Transition name="drawer-slide" :duration="320">
      <div
        v-if="modelValue"
        class="fixed inset-0 z-50 lg:hidden"
        role="dialog"
        aria-modal="true"
        :aria-label="t('common.menu')"
      >
        <div class="drawer-backdrop absolute inset-0 bg-black/65 backdrop-blur-sm" @click="close" />

        <aside
          class="drawer-panel absolute inset-y-0 right-0 flex w-[290px] max-w-[85vw] flex-col border-l border-white/15 bg-gradient-to-b from-back-prime via-back-prime to-back-secondary px-6 pb-6 pt-5 shadow-[-20px_0_60px_rgba(0,0,0,0.55)]"
        >
          <div class="flex items-center justify-between border-b border-white/15 pb-4">
            <span class="text-xs font-bold uppercase tracking-[0.2em] text-slate-200">
              {{ t('common.menu') }}
            </span>
            <div class="flex items-center gap-2">
              <LanguageToggle compact />
              <button
                type="button"
                class="flex size-9 cursor-pointer items-center justify-center rounded-full border border-white/25 bg-white/5 text-lg leading-none text-slate-100 transition hover:border-brand-green/60 hover:bg-white/15 hover:text-white"
                :aria-label="t('common.closeMenu')"
                @click="close"
              >
                &times;
              </button>
            </div>
          </div>

          <ul class="mt-4 flex flex-col">
            <li v-for="link in navLinks" :key="link.to" class="border-b border-white/10 last:border-b-0">
              <RouterLink
                :to="link.to"
                class="block py-3.5 text-base font-semibold text-slate-100 transition hover:translate-x-1 hover:text-brand-green"
                exact-active-class="!text-brand-green"
                @click="close"
              >
                {{ link.label }}
              </RouterLink>
            </li>
          </ul>

          <div class="relative mt-auto flex flex-col gap-2.5 border-t border-white/15 pt-5">
            <template v-if="isLoggedIn">
              <LogoutConfirmPopover
                :open="logoutConfirmOpen"
                position-class="bottom-full left-0 right-0 mb-2"
                @cancel="logoutConfirmOpen = false"
                @confirm="confirmLogout"
              />
              <BaseButton to="/dashboard" size="sm" block @click="close">
                <Icon name="dashboard" :size="15" />
                {{ t('nav.dashboard') }}
              </BaseButton>
              <BaseButton
                size="sm"
                variant="outlineLight"
                block
                :aria-expanded="logoutConfirmOpen"
                @click="logoutConfirmOpen = !logoutConfirmOpen"
              >
                <Icon name="logout" :size="14" />
                {{ t('nav.logout') }}
              </BaseButton>
            </template>
            <template v-else>
              <BaseButton to="/register" size="sm" block @click="close">
                {{ t('nav.signUp') }}
              </BaseButton>
              <BaseButton to="/login" size="sm" variant="outlineLight" block @click="close">
                {{ t('nav.signIn') }}
              </BaseButton>
            </template>
          </div>
        </aside>
      </div>
    </Transition>
  </Teleport>
</template>
