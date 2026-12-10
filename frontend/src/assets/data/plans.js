import { computed } from 'vue'
import { t } from '@/assets/js/i18n'

export const pricingHeader = computed(() => ({
  eyebrow: t('pricing.eyebrow'),
  title: t('pricing.title'),
  description: t('pricing.description'),
}))

// Used by the Landing Subscription section, Plan & Billing (/plan), and Plan Detail (/detail/:id).
export const plans = computed(() => [
  {
    id: 'free',
    tier: 'free',
    name: t('pricing.plans.free.name'),
    price: 'Rp0',
    period: t('pricing.plans.free.period'),
    featured: false,
    tag: t('pricing.plans.free.tag') || null,
    summary: t('pricing.plans.free.summary'),
    description: t('pricing.plans.free.description'),
    features: t('pricing.plans.free.features'),
    cta: { label: t('pricing.plans.free.ctaLabel'), variant: 'outlineLight' },
  },
  {
    id: 'pro',
    tier: 'pro',
    name: t('pricing.plans.pro.name'),
    price: 'Rp49.000',
    period: t('pricing.plans.pro.period'),
    featured: false,
    tag: t('pricing.plans.pro.tag') || null,
    summary: t('pricing.plans.pro.summary'),
    description: t('pricing.plans.pro.description'),
    features: t('pricing.plans.pro.features'),
    cta: { label: t('pricing.plans.pro.ctaLabel'), variant: 'primary' },
  },
  {
    id: 'pro-max',
    tier: 'pro_max',
    name: t('pricing.plans.proMax.name'),
    price: 'Rp99.000',
    period: t('pricing.plans.proMax.period'),
    featured: true,
    tag: t('pricing.plans.proMax.tag') || null,
    summary: t('pricing.plans.proMax.summary'),
    description: t('pricing.plans.proMax.description'),
    features: t('pricing.plans.proMax.features'),
    cta: { label: t('pricing.plans.proMax.ctaLabel'), variant: 'primary' },
  },
  {
    id: 'lifetime',
    tier: 'lifetime',
    name: t('pricing.plans.lifetime.name'),
    price: 'Rp2.499.000',
    period: t('pricing.plans.lifetime.period'),
    featured: false,
    tag: t('pricing.plans.lifetime.tag') || null,
    summary: t('pricing.plans.lifetime.summary'),
    description: t('pricing.plans.lifetime.description'),
    features: t('pricing.plans.lifetime.features'),
    cta: { label: t('pricing.plans.lifetime.ctaLabel'), variant: 'primary' },
  },
])

export const getPlanById = (id) => plans.value.find((plan) => plan.id === id) ?? null
