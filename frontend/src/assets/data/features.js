import { computed } from 'vue'
import { t } from '@/assets/js/i18n'

export const about = computed(() => ({
  eyebrow: t('about.eyebrow'),
  title: t('about.title'),
  description: t('about.description'),
}))

export const features = computed(() => [
  {
    id: 'listens-live',
    number: '01',
    title: t('about.f1Title'),
    description: t('about.f1Desc'),
  },
  {
    id: 'instant-verdict',
    number: '02',
    title: t('about.f2Title'),
    description: t('about.f2Desc'),
  },
  {
    id: 'start-anywhere',
    number: '03',
    title: t('about.f3Title'),
    description: t('about.f3Desc'),
  },
])
