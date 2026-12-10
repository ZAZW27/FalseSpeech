import { computed } from 'vue'
import { t } from '@/assets/js/i18n'

export const navLinks = computed(() => [
  { label: t('nav.home'), to: '/' },
  { label: t('nav.about'), to: '/about' },
  { label: t('nav.subscriptions'), to: '/subscription' },
  { label: t('nav.contact'), to: '/contact' },
])
