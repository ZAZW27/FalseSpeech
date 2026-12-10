import { computed } from 'vue'
import { t } from '@/assets/js/i18n'

export const hero = computed(() => ({
  badge: t('hero.badge'),
  headlineLead: t('hero.headlineLead'),
  headlineHighlight: t('hero.headlineHighlight'),
  subtext: t('hero.subtext'),
  cta: {
    label: t('hero.ctaLabel'),
    caption: t('hero.ctaCaption'),
  },
}))
