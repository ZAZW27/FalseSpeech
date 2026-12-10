import { computed } from 'vue'
import { t } from '@/assets/js/i18n'

// Mock live-analysis results. Tone maps to colors in src/assets/js/tone.js.
export const heroResults = computed(() => [
  {
    id: 'ai',
    verdict: t('hero.aiVerdict'),
    label: t('hero.aiLabel'),
    confidence: 97,
    tone: 'danger',
  },
  {
    id: 'human',
    verdict: t('hero.humanVerdict'),
    label: t('hero.humanLabel'),
    confidence: 94,
    tone: 'success',
  },
])
