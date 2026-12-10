import { computed } from 'vue'
import { t } from '@/assets/js/i18n'

export const brand = computed(() => ({
  name: 'False Speech',
  footerNote: t('common.privacyNote'),
  copyrightYear: 2026,
}))
