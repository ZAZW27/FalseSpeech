<script setup>
import { useI18n } from '@/assets/js/i18n'
import ConfidenceBar from '@/components/ui/charts/ConfidenceBar.vue'
import StatusChip from '@/components/ui/badges/StatusChip.vue'

defineProps({
  rows: { type: Array, default: () => [] },
})

const { t } = useI18n()
const columns = 'grid grid-cols-[0.8fr_1.8fr_0.9fr_1.5fr_1.2fr] items-center gap-4'
</script>

<template>
  <div class="rounded-3xl border border-white/15 bg-back-secondary/45">
    <div class="overflow-x-auto">
      <div class="min-w-[680px]" role="table" :aria-label="t('history.title')">
        <div
          :class="[columns, 'border-b border-white/15 px-6 py-4 text-xs font-bold uppercase tracking-wider text-slate-200']"
          role="row"
        >
          <span role="columnheader">ID</span>
          <span role="columnheader">{{ t('history.item.colTime') }}</span>
          <span role="columnheader">{{ t('history.item.colDuration') }}</span>
          <span role="columnheader">{{ t('history.item.colFakeProb') }}</span>
          <span role="columnheader">{{ t('history.item.colVerdict') }}</span>
        </div>

        <div
          v-for="row in rows"
          :key="row.id"
          :class="[columns, 'border-b border-white/10 px-6 py-4 text-sm text-white transition last:border-b-0 hover:bg-white/[0.04]']"
          role="row"
        >
          <span role="cell" class="tabular-nums text-slate-200">{{ row.sessionId }}</span>
          <span role="cell" class="font-medium">{{ row.date }}</span>
          <span role="cell" class="tabular-nums text-slate-200">{{ row.duration }}</span>
          <span role="cell" class="flex items-center gap-3">
            <ConfidenceBar :value="row.fakePercent" :tone="row.meta.tone" height-class="h-1.5" class="max-w-[90px]" />
            <span class="text-xs font-bold tabular-nums">{{ row.fakePercent }}%</span>
          </span>
          <span role="cell"><StatusChip :label="row.meta.label" :tone="row.meta.tone" /></span>
        </div>
      </div>
    </div>
  </div>
</template>
