import { computed } from 'vue'
import { t } from '@/assets/js/i18n'

// Sidebar links for the authenticated app.
export const appLinks = computed(() => [
  { label: t('nav.dashboard'), to: '/dashboard', icon: 'dashboard' },
  { label: t('nav.history'), to: '/history', icon: 'history' },
  { label: t('nav.subscription'), to: '/plan', icon: 'card' },
  { label: t('nav.profile'), to: '/profile', icon: 'profile' },
])
