<script setup>
import { useI18n } from '@/assets/js/i18n'

defineProps({
  rows: { type: Array, default: () => [] },
})

const { t } = useI18n()

const toneClass = {
  real: 'text-brand-green',
  fake: 'text-danger',
  uncertain: 'text-secondary',
}

const localizedLabel = (raw) => {
  const key = `dashboard.verdicts.${raw}`
  const val = t(key)
  return val !== key ? val : raw
}

const columns = 'grid grid-cols-[1.2fr_0.7fr_0.9fr_1.3fr_0.8fr] items-center gap-4'
</script>

<template>
  <section
    class="min-w-0 overflow-hidden rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 py-6 shadow-[0_12px_30px_rgba(0,0,0,0.22)]"
  >
    <header class="px-6">
      <h2 class="text-lg font-extrabold text-white">{{ t('dashboard.liveTable.title') }}</h2>
      <p class="mt-1 text-xs font-medium text-slate-200">{{ t('dashboard.liveTable.subtitle') }}</p>
    </header>

    <div class="mt-5 max-h-[320px] overflow-auto">
      <div class="min-w-[580px]" role="table" :aria-label="t('dashboard.liveTable.title')">
        <div
          :class="[
            columns,
            'sticky top-0 border-b border-white/15 bg-back-prime px-6 py-3 text-xs font-bold uppercase tracking-wider text-slate-200',
          ]"
          role="row"
        >
          <span role="columnheader">{{ t('dashboard.liveTable.colTime') }}</span>
          <span role="columnheader">{{ t('dashboard.liveTable.colChunk') }}</span>
          <span role="columnheader">{{ t('dashboard.liveTable.colSize') }}</span>
          <span role="columnheader">{{ t('dashboard.liveTable.colVerdict') }}</span>
          <span role="columnheader">{{ t('dashboard.liveTable.colFakeProb') }}</span>
        </div>

        <p v-if="!rows.length" class="px-6 py-8 text-sm text-slate-200">
          {{ t('dashboard.liveTable.empty') }}
        </p>

        <div
          v-for="row in rows"
          :key="row.id"
          :class="[
            columns,
            'border-b border-white/10 px-6 py-3 text-[13px] text-slate-100 tabular-nums transition hover:bg-white/[0.04]',
          ]"
          role="row"
        >
          <span role="cell">{{ row.time }}</span>
          <span role="cell">#{{ row.chunk }}</span>
          <span role="cell">{{ row.size.toLocaleString() }} B</span>
          <span role="cell" :class="['font-bold', toneClass[row.tone]]">{{ localizedLabel(row.label) }}</span>
          <span role="cell" class="font-semibold">{{ (row.fake * 100).toFixed(1) }}%</span>
        </div>
      </div>
    </div>
  </section>
</template>
