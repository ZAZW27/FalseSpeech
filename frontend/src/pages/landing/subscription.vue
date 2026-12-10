<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { pricingHeader, plans } from '@/assets/data/plans'
import { authFetch, clearToken, getToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import SectionHeader from '@/components/ui/sections/SectionHeader.vue'
import PricingCard from '@/components/ui/cards/PricingCard.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'

const TIER_RANK = { free: 0, pro: 1, pro_max: 2, lifetime: 3 }
const USER_CACHE_KEY = 'fs_cache_user'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()

const readCachedUser = () => {
  try {
    const raw = localStorage.getItem(USER_CACHE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

const currentUser = ref(getToken() ? readCachedUser() : null)

const isLoggedIn = computed(() => {
  void route.fullPath
  return Boolean(getToken())
})

const loadLoggedInUser = async () => {
  if (!getToken()) {
    currentUser.value = null
    return
  }
  try {
    const res = await authFetch('/api/users/me')
    if (res.status === 401) {
      clearToken()
      currentUser.value = null
      return
    }
    if (res.ok) {
      const fresh = await res.json()
      currentUser.value = fresh
      try {
        localStorage.setItem(USER_CACHE_KEY, JSON.stringify(fresh))
      } catch {}
    }
  } catch {
    // Keep cached user if offline
  }
}

const ctaForPlan = (plan) => {
  const targetTier = plan.tier || plan.id.replace('-', '_')

  // Logged-in user: show dynamic Current Plan / Upgrade / Downgrade consistent with /plan
  if (isLoggedIn.value && currentUser.value?.tier) {
    const activeTier = currentUser.value.tier
    if (targetTier === activeTier) {
      return {
        label: t('pricing.currentPlan'),
        variant: 'outlineLight',
        disabled: true,
        mode: 'current',
      }
    }
    const isUpgrade = (TIER_RANK[targetTier] ?? 0) > (TIER_RANK[activeTier] ?? 0)
    return {
      label: isUpgrade
        ? t('pricing.upgradeTo', { plan: plan.name })
        : t('pricing.downgradeTo', { plan: plan.name }),
      variant: isUpgrade ? 'primary' : 'outlineLight',
      disabled: false,
      mode: isUpgrade ? 'upgrade' : 'downgrade',
    }
  }

  // Guest visitor: unified brand CTA buttons
  return {
    label: plan.cta.label,
    variant: plan.id === 'free' ? 'outlineLight' : 'primary',
    disabled: false,
    mode: 'guest',
  }
}

const handlePlanClick = (plan) => {
  const meta = ctaForPlan(plan)
  if (meta.disabled) return

  if (!isLoggedIn.value) {
    if (plan.id === 'free') {
      router.push('/register')
      return
    }
    router.push({ name: 'detail', params: { id: plan.id } })
    return
  }

  // Logged in: route straight to /plan and pre-open the Upgrade or Downgrade dialog for this tier
  router.push({ path: '/plan', query: { tier: plan.id } })
}

onMounted(loadLoggedInUser)
</script>

<template>
  <section
    id="subscription"
    class="relative snap-start flex min-h-[100svh] flex-col justify-center overflow-hidden border-t border-white/10 bg-gradient-to-b from-[#1a2232] via-back-prime to-[#181f2c] py-16 md:py-20 lg:py-24"
  >
    <span
      class="pointer-events-none absolute left-1/2 top-16 -z-0 h-[360px] w-[720px] -translate-x-1/2 rounded-full bg-brand-green/10 blur-[140px]"
      aria-hidden="true"
    />

    <div class="relative z-10 mx-auto w-full max-w-[1440px] px-6 lg:px-12 xl:px-20">
      <SectionHeader
        align="center"
        tone="dark"
        :eyebrow="pricingHeader.eyebrow"
        :title="pricingHeader.title"
        :description="pricingHeader.description"
      />

      <div class="mt-12 grid gap-6 md:grid-cols-2 lg:mt-16 xl:grid-cols-4">
        <PricingCard v-for="plan in plans" :key="plan.id" :plan="plan" dark>
          <template #cta>
            <BaseButton
              :variant="ctaForPlan(plan).variant"
              :disabled="ctaForPlan(plan).disabled"
              size="lg"
              block
              class="mt-8"
              @click="handlePlanClick(plan)"
            >
              {{ ctaForPlan(plan).label }}
            </BaseButton>
          </template>
        </PricingCard>
      </div>
    </div>
  </section>
</template>
