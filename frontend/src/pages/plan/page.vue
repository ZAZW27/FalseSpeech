<script setup>
import { inject, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { plans } from '@/assets/data/plans'
import { authFetch, clearToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { formatDateTime, formatDuration, toPercent } from '@/assets/js/format'
import AppLayout from '@/components/layout/AppLayout.vue'
import PricingCard from '@/components/ui/cards/PricingCard.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import BaseModal from '@/components/ui/modals/BaseModal.vue'
import PageSkeleton from '@/components/ui/skeletons/PageSkeleton.vue'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const injectedUser = inject('appUser', ref(null))

const TIER_RANK = { free: 0, pro: 1, pro_max: 2, lifetime: 3 }
const toTier = (planId) => planId.replace('-', '_')

const upgradingTier = ref('')
const errorMessage = ref('')
const noticeMessage = ref('')

const tierLabel = (tier) => plans.value.find((plan) => toTier(plan.id) === tier)?.name ?? tier

const actionFor = (user, plan) => {
  const tier = toTier(plan.id)
  if (tier === user.tier) {
    return { label: t('pricing.currentPlan'), variant: 'outlineLight', disabled: true, isUpgrade: false }
  }
  const isUpgrade = (TIER_RANK[tier] ?? 0) > (TIER_RANK[user.tier] ?? 0)
  return {
    label: isUpgrade
      ? t('pricing.upgradeTo', { plan: plan.name })
      : t('pricing.downgradeTo', { plan: plan.name }),
    variant: isUpgrade ? 'primary' : 'outlineLight',
    disabled: false,
    isUpgrade,
  }
}

const readError = async (response) => {
  const body = await response.json().catch(() => ({}))
  return typeof body.detail === 'string' ? body.detail : `Request failed with status ${response.status}`
}

const handleUnauthorized = () => {
  clearToken()
  router.replace('/login')
}

// ---------- Upgrade ----------
const TIER_PRICE = { free: 0, pro: 49000, pro_max: 99000, lifetime: 2499000 }
const upgradePlan = ref(null)
const upgradeOpen = ref(false)
const upgradeError = ref('')

const planCreditOf = (user) => {
  if (!user) return 0
  const price = TIER_PRICE[user.tier] ?? 0
  if (price <= 0) return 0
  if (user.tier === 'lifetime') return price
  if (user.subscription_expires_at) {
    const expMs = new Date(user.subscription_expires_at).getTime()
    const remSecs = Math.max(0, (expMs - Date.now()) / 1000)
    return Math.round(price * Math.min(1, remSecs / (30 * 86400)))
  }
  return price
}

const netDueFor = (user, plan) => {
  const full = TIER_PRICE[toTier(plan?.id ?? '')] ?? 0
  return Math.max(0, full - planCreditOf(user))
}

const askUpgrade = (plan) => {
  errorMessage.value = ''
  noticeMessage.value = ''
  upgradeError.value = ''
  upgradePlan.value = plan
  upgradeOpen.value = true
}

const closeUpgrade = () => {
  if (upgradingTier.value) return
  upgradeOpen.value = false
}

const confirmUpgrade = async (paymentMethod, refresh) => {
  if (!upgradePlan.value || upgradingTier.value) return
  const targetTier = toTier(upgradePlan.value.id)
  errorMessage.value = ''
  noticeMessage.value = ''
  upgradeError.value = ''
  upgradingTier.value = targetTier

  try {
    const response = await authFetch('/api/subscription/upgrade', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_tier: targetTier, payment_method: paymentMethod }),
    })

    if (response.status === 401) return handleUnauthorized()
    if (!response.ok) throw new Error(await readError(response))

    const data = await response.json()
    if (data.paid_with_balance) {
      noticeMessage.value = t('plan.upgradedWithBalance', {
        name: upgradePlan.value.name,
        amount: formatRupiah(data.balance_used_idr),
      })
      upgradeOpen.value = false
      upgradingTier.value = ''
      await Promise.all([refresh(), loadPayments()])
      return
    }
    if (!data.payment_url) throw new Error('Payment link was not returned by the server.')
    try {
      localStorage.setItem('fs_pending_payment', '1')
    } catch {}
    window.location.href = data.payment_url
  } catch (error) {
    upgradeError.value = error.message
    upgradingTier.value = ''
  }
}

// ---------- Downgrade ----------
const downgradePlan = ref(null)
const downgradeOpen = ref(false)
const isDowngrading = ref(false)
const downgradeError = ref('')

const askDowngrade = (plan) => {
  errorMessage.value = ''
  noticeMessage.value = ''
  downgradeError.value = ''
  downgradePlan.value = plan
  downgradeOpen.value = true
}

const closeDowngrade = () => {
  if (isDowngrading.value) return
  downgradeOpen.value = false
}

const confirmDowngrade = async (refresh) => {
  if (!downgradePlan.value || isDowngrading.value) return
  isDowngrading.value = true
  downgradeError.value = ''

  try {
    const response = await authFetch('/api/subscription/downgrade', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_tier: toTier(downgradePlan.value.id) }),
    })

    if (response.status === 401) return handleUnauthorized()
    if (!response.ok) throw new Error(await readError(response))

    const result = await response.json().catch(() => ({}))
    const comp = Number(result?.compensation_idr) || 0
    noticeMessage.value =
      comp > 0
        ? t('plan.downgradedWithCredit', {
            name: downgradePlan.value.name,
            amount: formatRupiah(comp),
          })
        : t('plan.downgradedPlain', { name: downgradePlan.value.name })
    downgradeOpen.value = false
    await Promise.all([refresh(), loadPayments()])
  } catch (error) {
    downgradeError.value =
      error.message === 'Failed to fetch' ? t('auth.errServerUnreachable') : error.message
  } finally {
    isDowngrading.value = false
  }
}

const handleAction = (plan, action) => {
  if (action.disabled) return
  if (action.isUpgrade) {
    askUpgrade(plan)
    return
  }
  askDowngrade(plan)
}

// Pre-open Upgrade or Downgrade modal when routed from Landing Page (/plan?tier=pro-max)
const consumeQueryTier = (user) => {
  const qTier = String(route.query.tier || '').trim()
  if (!qTier || !user?.tier) return
  const matched = plans.value.find((p) => p.id === qTier || toTier(p.id) === qTier)
  router.replace({ path: '/plan', query: {} })
  if (!matched) return
  const act = actionFor(user, matched)
  if (!act.disabled) handleAction(matched, act)
}

watch(
  [injectedUser, () => route.query.tier],
  ([u]) => {
    if (u && route.query.tier) consumeQueryTier(u)
  },
  { immediate: true },
)

// ---------- Payment history ----------
const rawPayments = ref([])
const historyLoading = ref(true)
const historyError = ref('')

const formatRupiah = (amount) => `Rp${new Intl.NumberFormat('id-ID').format(Number(amount) || 0)}`

const loadPayments = async () => {
  historyLoading.value = true
  historyError.value = ''

  try {
    const response = await authFetch('/api/billing/history')

    if (response.status === 401) return handleUnauthorized()
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`)

    const data = await response.json()
    rawPayments.value = Array.isArray(data) ? data : []
  } catch {
    historyError.value = t('plan.historyError')
  } finally {
    historyLoading.value = false
  }
}

const formattedPayments = () =>
  rawPayments.value.map((item) => {
    const isDowngrade = item.status === 'downgrade'
    const isPending = item.status === 'pending'
    const statusKey = isDowngrade
      ? 'Credited'
      : isPending
        ? 'Pending'
        : item.status === 'success'
          ? 'Paid'
          : 'Failed'
    const statusLabelMap = {
      Paid: t('plan.statusPaid'),
      Credited: t('plan.statusCredited'),
      Pending: t('plan.statusPending'),
      Failed: t('plan.statusFailed'),
    }
    return {
      id: item.invoice_id,
      orderId: item.order_id,
      date: formatDateTime(item.paid_at ?? item.issued_at),
      description: isDowngrade
        ? t('plan.descDowngrade', { tier: tierLabel(item.tier) })
        : t('plan.descPlan', { tier: tierLabel(item.tier) }),
      amount: isDowngrade ? `+${formatRupiah(item.amount_idr)}` : formatRupiah(item.amount_idr),
      paymentUrl: item.payment_url || null,
      statusKey,
      statusLabel: statusLabelMap[statusKey],
    }
  })

const viewingOrder = ref('')
const downloadingPdfOrder = ref('')
const cancellingOrder = ref('')

const cancelPendingOrder = async (payment) => {
  if (cancellingOrder.value) return
  errorMessage.value = ''
  cancellingOrder.value = payment.orderId
  try {
    const res = await authFetch(`/api/billing/cancel/${encodeURIComponent(payment.orderId)}`, {
      method: 'POST',
    })
    if (res.status === 401) return handleUnauthorized()
    if (!res.ok) throw new Error(await readError(res))
    await loadPayments()
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    cancellingOrder.value = ''
  }
}

const downloadInvoicePdf = async (payment) => {
  if (downloadingPdfOrder.value) return
  errorMessage.value = ''
  downloadingPdfOrder.value = payment.orderId

  try {
    const response = await authFetch(`/api/billing/invoice/${encodeURIComponent(payment.orderId)}/pdf`)
    if (response.status === 401) return handleUnauthorized()
    if (!response.ok) throw new Error(await readError(response))

    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `FalseSpeech-Invoice-${payment.orderId}.pdf`
    document.body.appendChild(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 60000)
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    downloadingPdfOrder.value = ''
  }
}

const viewInvoice = async (payment) => {
  if (viewingOrder.value) return
  errorMessage.value = ''
  viewingOrder.value = payment.orderId

  const tab = window.open('', '_blank')

  try {
    const response = await authFetch(`/api/billing/invoice/${encodeURIComponent(payment.orderId)}`)

    if (response.status === 401) {
      tab?.close()
      return handleUnauthorized()
    }
    if (!response.ok) throw new Error(await readError(response))

    const html = await response.text()
    const blob = new Blob([html], { type: 'text/html' })
    const url = URL.createObjectURL(blob)

    if (tab) tab.location.href = url
    else window.open(url, '_blank')
    setTimeout(() => URL.revokeObjectURL(url), 60000)
  } catch (error) {
    tab?.close()
    errorMessage.value = error.message
  } finally {
    viewingOrder.value = ''
  }
}

const statusClasses = {
  Paid: 'bg-brand-green/20 text-brand-green border border-brand-green/40',
  Credited: 'bg-sky-400/20 text-sky-200 border border-sky-400/40',
  Pending: 'bg-amber-400/15 text-amber-200 border border-amber-400/35',
  Failed: 'bg-red-400/20 text-red-200 border border-red-400/40',
}

const historyColumns = 'grid grid-cols-[1.4fr_2fr_1.2fr_1fr_1.1fr] items-center gap-4'

onMounted(loadPayments)
</script>

<template>
  <AppLayout :title="t('plan.title')" :subtitle="t('plan.subtitle')">
    <template #default="{ user, refresh }">
      <div class="flex flex-col gap-8">
        <p
          v-if="errorMessage"
          class="rounded-xl border border-red-400/40 bg-red-400/10 px-4 py-3 text-sm font-medium text-red-200"
          role="alert"
        >
          {{ errorMessage }}
        </p>
        <p
          v-if="noticeMessage"
          class="rounded-xl border border-brand-green/40 bg-brand-green/10 px-4 py-3 text-sm font-medium text-secondary"
          role="status"
        >
          {{ noticeMessage }}
        </p>

        <!-- Top section: Current plan & Daily usage -->
        <div class="grid gap-6 lg:grid-cols-2">
          <section
            class="rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 p-6 shadow-[0_12px_30px_rgba(0,0,0,0.22)]"
          >
            <p class="text-xs font-bold uppercase tracking-wider text-slate-200">
              {{ t('plan.currentPlan') }}
            </p>
            <h2 class="mt-2 text-3xl font-extrabold text-white">{{ tierLabel(user.tier) }}</h2>
          </section>

          <section
            class="rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 p-6 shadow-[0_12px_30px_rgba(0,0,0,0.22)]"
          >
            <p class="text-xs font-bold uppercase tracking-wider text-slate-200">{{ t('plan.usage') }}</p>

            <p
              v-if="user.tier === 'lifetime'"
              class="mt-3 text-3xl font-extrabold uppercase tracking-wide text-brand-green"
            >
              {{ t('plan.unlimitedPower') }}
            </p>

            <div v-else class="mt-3">
              <p class="text-sm font-semibold tabular-nums text-white">
                {{
                  t('plan.usedOfLimit', {
                    used: formatDuration(user.quota_used),
                    limit: formatDuration(user.quota_limit),
                  })
                }}
              </p>
              <div
                class="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-back-prime"
                role="progressbar"
                :aria-label="t('plan.usage')"
                aria-valuemin="0"
                aria-valuemax="100"
                :aria-valuenow="toPercent(user.quota_used, user.quota_limit)"
              >
                <div
                  class="h-full rounded-full bg-brand-green transition-all"
                  :style="{ width: `${toPercent(user.quota_used, user.quota_limit)}%` }"
                />
              </div>
              <p class="mt-2 text-xs font-medium text-slate-200">
                {{ t('plan.pctOfQuota', { pct: toPercent(user.quota_used, user.quota_limit) }) }}
              </p>
            </div>
          </section>
        </div>

        <!-- Compare plans (matches Landing Page card & CTA styling) -->
        <section>
          <h2 class="text-xl font-bold text-white">{{ t('plan.comparePlans') }}</h2>

          <div class="mt-5 grid gap-5 md:grid-cols-2 xl:grid-cols-4">
            <PricingCard v-for="plan in plans" :key="plan.id" :plan="plan" dark>
              <template #cta>
                <BaseButton
                  size="lg"
                  block
                  class="mt-8"
                  :variant="actionFor(user, plan).variant"
                  :disabled="actionFor(user, plan).disabled || upgradingTier !== ''"
                  @click="handleAction(plan, actionFor(user, plan))"
                >
                  {{
                    upgradingTier === toTier(plan.id)
                      ? t('plan.redirecting')
                      : actionFor(user, plan).label
                  }}
                </BaseButton>
              </template>
            </PricingCard>
          </div>
        </section>

        <!-- Payment history -->
        <section>
          <h2 class="text-xl font-bold text-white">{{ t('plan.paymentHistory') }}</h2>

          <PageSkeleton v-if="historyLoading" variant="payments" :show-header="false" />

          <div v-else-if="historyError" class="mt-5 flex flex-wrap items-center gap-4" role="alert">
            <p class="text-sm text-red-200">{{ historyError }}</p>
            <BaseButton size="sm" variant="outlineLight" @click="loadPayments">
              {{ t('common.tryAgain') }}
            </BaseButton>
          </div>

          <p
            v-else-if="!rawPayments.length"
            class="mt-5 rounded-3xl border border-white/15 bg-back-secondary/35 px-6 py-10 text-center text-sm text-slate-200"
          >
            {{ t('plan.noPayments') }}
          </p>

          <div
            v-else
            class="mt-5 overflow-hidden rounded-3xl border border-white/15 bg-back-secondary/35 shadow-[0_12px_30px_rgba(0,0,0,0.2)]"
          >
            <div class="overflow-x-auto">
              <div class="min-w-[660px]" role="table" :aria-label="t('plan.paymentHistory')">
                <div
                  :class="[
                    historyColumns,
                    'border-b border-white/15 bg-back-prime/60 px-6 py-4 text-xs font-bold uppercase tracking-wider text-slate-200',
                  ]"
                  role="row"
                >
                  <span role="columnheader">{{ t('plan.colDate') }}</span>
                  <span role="columnheader">{{ t('plan.colDesc') }}</span>
                  <span role="columnheader">{{ t('plan.colAmount') }}</span>
                  <span role="columnheader">{{ t('plan.colStatus') }}</span>
                  <span role="columnheader">{{ t('plan.colInvoice') }}</span>
                </div>

                <div
                  v-for="payment in formattedPayments()"
                  :key="payment.id"
                  :class="[
                    historyColumns,
                    'border-b border-white/10 px-6 py-4 text-sm text-white transition hover:bg-white/[0.03] last:border-b-0',
                  ]"
                  role="row"
                >
                  <span role="cell" class="font-medium text-slate-100">{{ payment.date }}</span>
                  <span role="cell" class="text-slate-200">{{ payment.description }}</span>
                  <span role="cell" class="font-semibold tabular-nums text-white">{{ payment.amount }}</span>
                  <span role="cell">
                    <span
                      :class="[
                        'inline-flex rounded-full px-3 py-1 text-xs font-bold',
                        statusClasses[payment.statusKey],
                      ]"
                    >
                      {{ payment.statusLabel }}
                    </span>
                  </span>
                  <span role="cell" class="flex items-center gap-3">
                    <template v-if="payment.statusKey === 'Pending'">
                      <a
                        v-if="payment.paymentUrl"
                        :href="payment.paymentUrl"
                        class="font-bold text-amber-200 transition hover:text-amber-100 hover:underline"
                      >
                        {{ t('plan.payNow') }}
                      </a>
                      <button
                        type="button"
                        class="cursor-pointer text-xs font-bold text-red-300 transition hover:text-red-200 hover:underline disabled:opacity-50"
                        :disabled="cancellingOrder !== ''"
                        @click="cancelPendingOrder(payment)"
                      >
                        {{ cancellingOrder === payment.orderId ? '...' : t('common.cancel') }}
                      </button>
                    </template>
                    <template v-else>
                      <button
                        type="button"
                        class="cursor-pointer font-bold text-brand-green transition hover:text-secondary hover:underline disabled:opacity-50"
                        :disabled="viewingOrder !== ''"
                        @click="viewInvoice(payment)"
                      >
                        {{ viewingOrder === payment.orderId ? t('plan.opening') : t('plan.view') }}
                      </button>
                      <button
                        type="button"
                        class="cursor-pointer rounded-lg border border-white/25 bg-white/[0.06] px-2.5 py-1 text-xs font-bold text-slate-100 transition hover:-translate-y-0.5 hover:border-brand-green/60 hover:bg-brand-green/15 hover:text-secondary disabled:opacity-50"
                        :disabled="downloadingPdfOrder !== ''"
                        @click="downloadInvoicePdf(payment)"
                      >
                        {{ downloadingPdfOrder === payment.orderId ? '...' : 'PDF' }}
                      </button>
                    </template>
                  </span>
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>

      <!-- Upgrade payment method modal -->
      <BaseModal
        :model-value="upgradeOpen"
        :label="t('plan.upgradeTitle', { name: upgradePlan?.name ?? '' })"
        @update:model-value="closeUpgrade"
      >
        <div class="rounded-t-3xl border border-white/15 bg-back-prime p-6 text-white sm:p-8 md:rounded-3xl">
          <h2 class="text-2xl font-extrabold">
            {{ t('plan.upgradeTitle', { name: upgradePlan?.name ?? '' }) }}
          </h2>
          <div class="mt-4 rounded-2xl border border-white/15 bg-white/[0.04] p-4 text-xs text-slate-200">
            <div class="flex justify-between">
              <span>{{ t('plan.planPrice') }}</span>
              <span class="font-semibold text-white">
                {{ formatRupiah(TIER_PRICE[toTier(upgradePlan?.id ?? '')] ?? 0) }}
              </span>
            </div>
            <div v-if="planCreditOf(user) > 0" class="mt-1.5 flex justify-between text-brand-green">
              <span>{{ t('plan.currentPlanCredit', { tier: tierLabel(user.tier) }) }}</span>
              <span>-{{ formatRupiah(planCreditOf(user)) }}</span>
            </div>
            <div class="mt-2 flex justify-between border-t border-white/15 pt-2 text-sm font-bold text-white">
              <span>{{ t('plan.amountDue') }}</span>
              <span>{{ formatRupiah(netDueFor(user, upgradePlan)) }}</span>
            </div>
            <div class="mt-1.5 flex justify-between">
              <span>{{ t('plan.yourBalance') }}</span>
              <span class="font-bold text-brand-green">{{ formatRupiah(user.balance) }}</span>
            </div>
          </div>

          <p
            v-if="upgradeError"
            class="mt-4 rounded-xl border border-red-400/40 bg-red-400/10 px-4 py-3 text-sm font-medium text-red-200"
            role="alert"
          >
            {{ upgradeError }}
          </p>

          <div class="mt-6 flex flex-col gap-3">
            <BaseButton
              v-if="netDueFor(user, upgradePlan) === 0 || (Number(user.balance) || 0) >= netDueFor(user, upgradePlan)"
              block
              variant="primary"
              :disabled="upgradingTier !== ''"
              @click="confirmUpgrade('balance', refresh)"
            >
              {{
                upgradingTier
                  ? t('auth.processingBtn')
                  : t('plan.payWithBalance', { amount: formatRupiah(netDueFor(user, upgradePlan)) })
              }}
            </BaseButton>

            <BaseButton
              v-else-if="(Number(user.balance) || 0) > 0"
              block
              variant="primary"
              :disabled="upgradingTier !== ''"
              @click="confirmUpgrade('hybrid', refresh)"
            >
              {{
                upgradingTier
                  ? t('plan.redirecting')
                  : t('plan.useBalancePlusMidtrans', {
                      amount: formatRupiah(netDueFor(user, upgradePlan) - (Number(user.balance) || 0)),
                    })
              }}
            </BaseButton>

            <BaseButton
              v-if="netDueFor(user, upgradePlan) > 0"
              block
              :variant="(Number(user.balance) || 0) > 0 ? 'outlineLight' : 'primary'"
              :disabled="upgradingTier !== ''"
              @click="confirmUpgrade('midtrans', refresh)"
            >
              {{
                upgradingTier
                  ? t('plan.redirecting')
                  : t('plan.payWithMidtrans', { amount: formatRupiah(netDueFor(user, upgradePlan)) })
              }}
            </BaseButton>

            <BaseButton block variant="ghost" :disabled="upgradingTier !== ''" @click="closeUpgrade">
              {{ t('common.cancel') }}
            </BaseButton>
          </div>
        </div>
      </BaseModal>

      <!-- Downgrade confirmation -->
      <BaseModal
        :model-value="downgradeOpen"
        :label="t('plan.downgradeTitle', { name: downgradePlan?.name ?? '' })"
        @update:model-value="closeDowngrade"
      >
        <div class="rounded-t-3xl border border-white/15 bg-back-prime p-6 text-white sm:p-8 md:rounded-3xl">
          <h2 class="text-2xl font-extrabold">
            {{ t('plan.downgradeTitle', { name: downgradePlan?.name ?? '' }) }}
          </h2>
          <p class="mt-3 text-sm leading-relaxed text-slate-200">
            {{
              t('plan.downgradeBody', {
                current: tierLabel(user.tier),
                target: downgradePlan?.name ?? '',
              })
            }}
          </p>

          <p
            v-if="downgradeError"
            class="mt-5 rounded-xl border border-red-400/40 bg-red-400/10 px-4 py-3 text-sm font-medium text-red-200"
            role="alert"
          >
            {{ downgradeError }}
          </p>

          <div class="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
            <BaseButton variant="outlineLight" :disabled="isDowngrading" @click="closeDowngrade">
              {{ t('plan.keepMyPlan') }}
            </BaseButton>
            <BaseButton variant="primary" :disabled="isDowngrading" @click="confirmDowngrade(refresh)">
              {{ isDowngrading ? t('plan.downgrading') : t('plan.yesDowngrade') }}
            </BaseButton>
          </div>
        </div>
      </BaseModal>
    </template>
  </AppLayout>
</template>
