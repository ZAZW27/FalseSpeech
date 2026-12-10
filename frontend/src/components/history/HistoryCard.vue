<script setup>
import { useI18n } from '@/assets/js/i18n'
import ConfidenceBar from '@/components/ui/charts/ConfidenceBar.vue'
import StatusChip from '@/components/ui/badges/StatusChip.vue'

defineProps({
  row: { type: Object, required: true },
})

const { t } = useI18n()
</script>

<template>
  <article class="rounded-2xl border border-white/15 bg-back-secondary/45 p-5">
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <p class="text-sm tabular-nums text-slate-200">{{ row.sessionId }}</p>
        <p class="mt-1 text-sm font-semibold text-white">{{ row.date }}</p>
      </div>
      <StatusChip :label="row.meta.label" :tone="row.meta.tone" />
    </div>

    <dl class="mt-4 grid grid-cols-2 gap-4 text-sm">
      <div>
        <dt class="text-[11px] font-bold uppercase tracking-wider text-slate-200">
          {{ t('history.item.colDuration') }}
        </dt>
        <dd class="mt-1 tabular-nums text-white">{{ row.duration }}</dd>
      </div>
      <div>
        <dt class="text-[11px] font-bold uppercase tracking-wider text-slate-200">
          {{ t('history.item.colFakeProb') }}
        </dt>
        <dd class="mt-1 flex items-center gap-3">
          <ConfidenceBar :value="row.fakePercent" :tone="row.meta.tone" height-class="h-1.5" class="max-w-[70px]" />
          <span class="text-xs font-bold tabular-nums text-white">{{ row.fakePercent }}%</span>
        </dd>
      </div>
    </dl>
  </article>
</template>
