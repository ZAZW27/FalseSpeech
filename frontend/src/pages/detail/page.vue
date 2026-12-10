<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getPlanById } from '@/assets/data/plans'
import { authFetch, clearToken, getToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import PlanTag from '@/components/ui/badges/PlanTag.vue'
import Icon from '@/components/ui/icons/Icon.vue'

const TIER_PRICE = { free: 0, pro: 49000, pro_max: 99000, lifetime: 2499000 }
const TIER_RANK = { free: 0, pro: 1, pro_max: 2, lifetime: 3 }

const route = useRoute()
const router = useRouter()
const { t } = useI18n()

const plan = computed(() => getPlanById(route.params.id))
const targetTier = computed(() => (plan.value ? plan.value.id.replace('-', '_') : ''))
const targetPrice = computed(() => TIER_PRICE[targetTier.value] ?? 0)

const user = ref(null)
const isLoggedIn = computed(() => Boolean(getToken()))
const isProcessing = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const formatRupiah = (amount) =>
  `Rp${new Intl.NumberFormat('id-ID').format(Number(amount) || 0)}`

const userBalance = computed(() => Number(user.value?.balance) || 0)
const currentPlanCredit = computed(() => {
  if (!user.value) return 0
  const price = TIER_PRICE[user.value.tier] ?? 0
  if (price <= 0) return 0
  if (user.value.tier === 'lifetime') return price
  if (user.value.subscription_expires_at) {
    const expMs = new Date(user.value.subscription_expires_at).getTime()
    const remSecs = Math.max(0, (expMs - Date.now()) / 1000)
    const ratio = Math.min(1, remSecs / (30 * 86400))
    return Math.round(price * ratio)
  }
  return price
})
const netAmountDue = computed(() => Math.max(0, targetPrice.value - currentPlanCredit.value))
const isCurrentPlan = computed(() => user.value?.tier === targetTier.value)
const isUpgrade = computed(() => {
  if (!user.value) return true
  return (TIER_RANK[targetTier.value] ?? 0) > (TIER_RANK[user.value.tier] ?? 0)
})
const canPayFullBalance = computed(
  () => netAmountDue.value === 0 || userBalance.value >= netAmountDue.value,
)
const canPayHybrid = computed(
  () =>
    netAmountDue.value > 0 &&
    userBalance.value > 0 &&
    userBalance.value < netAmountDue.value,
)
const remainingAfterBalance = computed(() =>
  Math.max(0, netAmountDue.value - userBalance.value),
)

const loadAccount = async () => {
  if (!getToken()) return
  try {
    const res = await authFetch('/api/users/me')
    if (res.status === 401) {
      clearToken()
      user.value = null
      return
    }
    if (res.ok) user.value = await res.json()
  } catch {
    // Ignore network errors while viewing public plan details
  }
}

const checkout = async (paymentMethod) => {
  if (!getToken()) {
    router.push('/login')
    return
  }
  if (isProcessing.value || !targetTier.value) return

  errorMessage.value = ''
  successMessage.value = ''
  isProcessing.value = true

  try {
    const res = await authFetch('/api/subscription/upgrade', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        target_tier: targetTier.value,
        payment_method: paymentMethod,
      }),
    })
    if (res.status === 401) {
      clearToken()
      router.push('/login')
      return
    }
    const data = await res.json().catch(() => ({}))
    if (!res.ok) {
      throw new Error(data?.detail || `Checkout failed (${res.status})`)
    }
    if (data.paid_with_balance) {
      successMessage.value = t('detail.upgradedRedirect', { name: plan.value.name })
      await loadAccount()
      setTimeout(() => router.push('/plan'), 1200)
      return
    }
    if (!data.payment_url) {
      throw new Error('Payment link was not returned by the server.')
    }
    window.location.href = data.payment_url
  } catch (err) {
    errorMessage.value = err.message || t('auth.errSomethingWrong')
  } finally {
    isProcessing.value = false
  }
}

onMounted(loadAccount)
</script>

<template>
  <section
    class="relative min-h-[100svh] overflow-hidden bg-[#1d2739] pb-16 pt-32 md:pb-24 md:pt-40 lg:pb-[130px]"
  >
    <div
      class="pointer-events-none absolute inset-0 bg-[linear-gradient(-30deg,transparent_5%,rgba(220,200,250,0.10)_50%,transparent_95%)]"
    />

    <div class="relative mx-auto w-full max-w-[1440px] px-6 lg:px-12 xl:px-20">
      <BaseButton
        :to="isLoggedIn ? '/plan' : '/subscription'"
        variant="outlineLight"
        size="sm"
        class="mb-8"
      >
        {{ t('detail.backToPlans') }}
      </BaseButton>

      <div v-if="plan" class="grid gap-12 lg:grid-cols-2 lg:gap-20">
        <div>
          <div class="flex items-center gap-3">
            <h1 class="text-4xl font-extrabold text-white md:text-5xl">{{ plan.name }}</h1>
            <PlanTag v-if="plan.tag" :label="plan.tag" />
          </div>
          <p
            class="mt-6 bg-linear-to-br from-brand-green to-secondary bg-clip-text text-4xl font-extrabold text-transparent"
          >
            {{ plan.price }}
          </p>
          <p class="mt-1 text-sm font-medium text-slate-200">{{ plan.period }}</p>
          <p class="mt-8 max-w-[540px] text-base leading-relaxed text-slate-200">
            {{ plan.description }}
          </p>

          <div
            v-if="user"
            class="mt-8 inline-flex items-center gap-4 rounded-2xl border border-white/20 bg-white/[0.06] px-5 py-3.5 text-sm"
          >
            <span class="text-slate-200">{{ t('detail.yourBalance') }}</span>
            <span class="text-base font-extrabold text-brand-green">
              {{ formatRupiah(userBalance) }}
            </span>
          </div>
        </div>

        <div
          class="rounded-3xl border border-white/15 bg-white/[0.05] p-8 shadow-[0_18px_44px_rgba(0,0,0,0.28)] backdrop-blur md:p-10"
        >
          <h2 class="text-xl font-bold text-white">{{ t('detail.whatsIncluded') }}</h2>
          <ul class="mt-6 flex flex-col gap-4">
            <li
              v-for="feature in plan.features"
              :key="feature"
              class="flex items-center gap-3 text-[15px] text-slate-100"
            >
              <span
                class="flex size-[22px] shrink-0 items-center justify-center rounded-full bg-brand-green/25 text-brand-green"
              >
                <Icon name="check" :size="14" />
              </span>
              {{ feature }}
            </li>
          </ul>

          <p
            v-if="errorMessage"
            class="mt-6 rounded-xl border border-red-400/40 bg-red-400/10 px-4 py-3 text-sm text-red-200"
            role="alert"
          >
            {{ errorMessage }}
          </p>
          <p
            v-if="successMessage"
            class="mt-6 rounded-xl border border-brand-green/40 bg-brand-green/10 px-4 py-3 text-sm text-brand-green"
            role="status"
          >
            {{ successMessage }}
          </p>

          <div class="mt-8 flex flex-col gap-3">
            <BaseButton v-if="!isLoggedIn" size="lg" block @click="router.push('/login')">
              {{ t('detail.loginToSubscribe') }}
            </BaseButton>

            <BaseButton
              v-else-if="isCurrentPlan"
              size="lg"
              block
              variant="outlineLight"
              disabled
            >
              {{ t('detail.currentPlan') }}
            </BaseButton>

            <BaseButton
              v-else-if="!isUpgrade"
              size="lg"
              block
              variant="outlineLight"
              :to="{ path: '/plan', query: { tier: plan.id } }"
            >
              {{ t('detail.manageDowngrade') }}
            </BaseButton>

            <template v-else>
              <div
                v-if="currentPlanCredit > 0"
                class="rounded-xl border border-white/15 bg-white/[0.04] p-4 text-xs text-slate-200"
              >
                <div class="flex justify-between">
                  <span>{{ t('plan.planPrice') }}</span>
                  <span class="font-semibold text-white">{{ formatRupiah(targetPrice) }}</span>
                </div>
                <div class="mt-1 flex justify-between text-brand-green">
                  <span>{{ t('plan.currentPlanCredit', { tier: user?.tier ?? '' }) }}</span>
                  <span>-{{ formatRupiah(currentPlanCredit) }}</span>
                </div>
                <div class="mt-2 flex justify-between border-t border-white/15 pt-2 text-sm font-bold text-white">
                  <span>{{ t('plan.amountDue') }}</span>
                  <span>{{ formatRupiah(netAmountDue) }}</span>
                </div>
              </div>

              <BaseButton
                v-if="canPayFullBalance"
                size="lg"
                block
                :disabled="isProcessing"
                @click="checkout('balance')"
              >
                {{
                  isProcessing
                    ? t('auth.processingBtn')
                    : t('plan.payWithBalance', { amount: formatRupiah(netAmountDue) })
                }}
              </BaseButton>

              <BaseButton
                v-if="canPayHybrid"
                size="lg"
                block
                :disabled="isProcessing"
                @click="checkout('hybrid')"
              >
                {{
                  isProcessing
                    ? t('plan.redirecting')
                    : t('plan.useBalancePlusMidtrans', { amount: formatRupiah(remainingAfterBalance) })
                }}
              </BaseButton>

              <BaseButton
                v-if="netAmountDue > 0"
                size="lg"
                block
                :variant="canPayFullBalance || canPayHybrid ? 'outlineLight' : 'primary'"
                :disabled="isProcessing"
                @click="checkout('midtrans')"
              >
                {{
                  isProcessing
                    ? t('plan.redirecting')
                    : t('plan.payWithMidtrans', { amount: formatRupiah(netAmountDue) })
                }}
              </BaseButton>
            </template>
          </div>
        </div>
      </div>

      <div v-else class="max-w-[480px]" role="alert">
        <h1 class="text-3xl font-extrabold text-white">{{ t('detail.planNotFound') }}</h1>
        <p class="mt-4 text-slate-200">
          {{ t('detail.noPlanWithId', { id: route.params.id }) }}
        </p>
        <BaseButton to="/subscription" class="mt-8">{{ t('detail.viewAllPlans') }}</BaseButton>
      </div>
    </div>
  </section>
</template>
