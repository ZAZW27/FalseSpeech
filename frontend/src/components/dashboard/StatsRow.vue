<script setup>
import { computed } from 'vue'
import { useI18n } from '@/assets/js/i18n'
import { formatDuration, toPercent } from '@/assets/js/format'
import StatCard from '@/components/ui/cards/StatCard.vue'

const props = defineProps({
  usedSeconds: { type: Number, default: 0 },
  limitSeconds: { type: Number, default: 0 },
  total: { type: Number, default: 0 },
  ai: { type: Number, default: 0 },
  human: { type: Number, default: 0 },
})

const { t } = useI18n()

const share = (count) => (props.total ? Math.round((count / props.total) * 100) : 0)

const cards = computed(() => {
  const used = toPercent(props.usedSeconds, props.limitSeconds)
  return [
    {
      id: 'listening',
      icon: 'history',
      tone: 'blue',
      label: t('dashboard.stats.listeningToday'),
      value: formatDuration(props.usedSeconds),
      sub: t('dashboard.stats.ofDailyLimit', {
        limit: formatDuration(props.limitSeconds),
        pct: used,
      }),
      progress: used,
    },
    {
      id: 'checks',
      icon: 'pen',
      tone: 'cyan',
      label: t('dashboard.stats.totalChecks'),
      value: props.total,
      sub: t('dashboard.stats.allSessions'),
      progress: null,
    },
    {
      id: 'ai',
      icon: 'flag',
      tone: 'danger',
      label: t('dashboard.stats.aiFlagged'),
      value: props.ai,
      sub: t('dashboard.stats.ofAllChecks', { pct: share(props.ai) }),
      progress: null,
    },
    {
      id: 'human',
      icon: 'user',
      tone: 'success',
      label: t('dashboard.stats.humanVoices'),
      value: props.human,
      sub: t('dashboard.stats.ofAllChecks', { pct: share(props.human) }),
      progress: null,
    },
  ]
})
</script>

<template>
  <div class="grid grid-cols-2 gap-4 xl:grid-cols-4 xl:gap-5">
    <StatCard
      v-for="card in cards"
      :key="card.id"
      :icon="card.icon"
      :tone="card.tone"
      :label="card.label"
      :value="card.value"
      :sub="card.sub"
      :progress="card.progress"
    />
  </div>
</template>
