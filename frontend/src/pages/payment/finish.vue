<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { authFetch, clearToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import AppLayout from '@/components/layout/AppLayout.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()

const orderId = computed(() => String(route.query.order_id ?? ''))
const txStatus = computed(() => String(route.query.transaction_status ?? 'settlement').toLowerCase())

const isRefreshing = ref(true)
const userTier = ref('')

const statusMeta = computed(() => {
  if (txStatus.value === 'settlement' || txStatus.value === 'capture') {
    return {
      badge: t('paymentFinish.confirmedBadge'),
      title: t('paymentFinish.confirmedTitle'),
      description: t('paymentFinish.confirmedDesc'),
      tone: 'text-brand-green border-brand-green/50 bg-brand-green/15',
    }
  }
  if (txStatus.value === 'pending') {
    return {
      badge: t('paymentFinish.pendingBadge'),
      title: t('paymentFinish.pendingTitle'),
      description: t('paymentFinish.pendingDesc'),
      tone: 'text-secondary border-secondary/45 bg-secondary/12',
    }
  }
  return {
    badge: t('paymentFinish.incompleteBadge'),
    title: t('paymentFinish.incompleteTitle'),
    description: t('paymentFinish.incompleteDesc'),
    tone: 'text-danger border-danger/45 bg-danger/12',
  }
})

const refreshAccount = async () => {
  isRefreshing.value = true
  try {
    const syncRes = await authFetch('/api/payment/sync', { method: 'POST' })
    if (syncRes.status === 401) {
      clearToken()
      router.replace('/login')
      return
    }
    if (syncRes.ok) {
      const synced = await syncRes.json()
      userTier.value = synced?.user?.tier ?? ''
      return
    }
    const res = await authFetch('/api/users/me')
    if (res.status === 401) {
      clearToken()
      router.replace('/login')
      return
    }
    if (res.ok) {
      const data = await res.json()
      userTier.value = data.tier ?? ''
    }
  } finally {
    isRefreshing.value = false
  }
}

onMounted(refreshAccount)
</script>

<template>
  <AppLayout :title="t('paymentFinish.pageTitle')" :subtitle="t('paymentFinish.pageSubtitle')">
    <section
      class="mx-auto flex max-w-[560px] flex-col items-center rounded-3xl border border-white/15 bg-back-secondary/45 p-8 text-center shadow-[0_14px_36px_rgba(0,0,0,0.28)]"
    >
      <span :class="['rounded-full border px-4 py-1 text-xs font-bold uppercase tracking-wider', statusMeta.tone]">
        {{ statusMeta.badge }}
      </span>

      <h2 class="mt-5 text-2xl font-extrabold text-white">
        {{ statusMeta.title }}
      </h2>
      <p class="mt-3 text-sm leading-relaxed text-slate-200">
        {{ statusMeta.description }}
      </p>

      <dl
        v-if="orderId || userTier"
        class="mt-6 w-full rounded-2xl border border-white/15 bg-back-prime/75 p-4 text-left text-sm"
      >
        <div v-if="orderId" class="flex justify-between py-1">
          <dt class="text-slate-200">{{ t('paymentFinish.orderId') }}</dt>
          <dd class="tabular-nums font-semibold text-white">{{ orderId }}</dd>
        </div>
        <div v-if="userTier" class="flex justify-between py-1">
          <dt class="text-slate-200">{{ t('paymentFinish.activeTier') }}</dt>
          <dd class="font-extrabold uppercase text-brand-green">{{ userTier.replace('_', ' ') }}</dd>
        </div>
      </dl>

      <div class="mt-8 flex w-full flex-col gap-3 sm:flex-row sm:justify-center">
        <BaseButton to="/dashboard" class="w-full sm:w-auto">
          {{ t('paymentFinish.goDashboard') }}
        </BaseButton>
        <BaseButton to="/plan" variant="outlineLight" class="w-full sm:w-auto">
          {{ t('paymentFinish.viewPlanBilling') }}
        </BaseButton>
      </div>
    </section>
  </AppLayout>
</template>
