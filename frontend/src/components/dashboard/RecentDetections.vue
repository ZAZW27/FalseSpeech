<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { useI18n } from '@/assets/js/i18n'
import { confidenceOf, getVerdictMeta } from '@/assets/js/historyStats'
import { formatClock, formatSessionTime } from '@/assets/js/format'
import StatusChip from '@/components/ui/badges/StatusChip.vue'
import ConfidenceBar from '@/components/ui/charts/ConfidenceBar.vue'
import Icon from '@/components/ui/icons/Icon.vue'

const props = defineProps({
  history: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  limit: { type: Number, default: 5 },
})

const { lang, t } = useI18n()

const rows = computed(() => {
  void lang.value
  return [...props.history]
    .sort((a, b) => new Date(b.started_at) - new Date(a.started_at))
    .slice(0, props.limit)
    .map((item) => ({
      id: item.session_id,
      time: formatSessionTime(item.started_at),
      duration: formatClock(item.duration),
      meta: getVerdictMeta(item.verdict),
      confidence: confidenceOf(item),
    }))
})

const columns = 'grid grid-cols-[1.5fr_0.8fr_1.3fr_1.4fr] items-center gap-4'
</script>

<template>
  <section class="min-w-0 overflow-hidden rounded-3xl border border-white/15 bg-back-secondary/45 py-6">
    <header class="flex items-center justify-between px-6">
      <h2 class="text-lg font-extrabold text-white">{{ t('dashboard.recent.title') }}</h2>
      <RouterLink to="/history" class="flex items-center gap-1 text-sm font-bold text-secondary hover:underline">
        {{ t('dashboard.recent.viewAll') }}
        <Icon name="chevron-right" :size="16" />
      </RouterLink>
    </header>

    <div class="mt-5 overflow-x-auto">
      <div class="min-w-[520px]" role="table" :aria-label="t('dashboard.recent.title')">
        <div
          :class="[columns, 'border-b border-white/15 px-6 pb-3 text-xs font-bold uppercase tracking-wider text-slate-200']"
          role="row"
        >
          <span role="columnheader">{{ t('dashboard.recent.colTime') }}</span>
          <span role="columnheader">{{ t('dashboard.recent.colDuration') }}</span>
          <span role="columnheader">{{ t('dashboard.recent.colVerdict') }}</span>
          <span role="columnheader">{{ t('dashboard.recent.colConfidence') }}</span>
        </div>

        <p v-if="loading" class="px-6 py-8 text-sm text-slate-200" role="status">{{ t('dashboard.recent.loading') }}</p>
        <p v-else-if="error" class="px-6 py-8 text-sm text-danger" role="alert">{{ error }}</p>
        <p v-else-if="!rows.length" class="px-6 py-8 text-sm text-slate-200">{{ t('dashboard.recent.empty') }}</p>

        <template v-else>
          <div
            v-for="row in rows"
            :key="row.id"
            :class="[columns, 'border-b border-white/10 px-6 py-4 text-sm text-slate-100']"
            role="row"
          >
            <span role="cell" class="font-medium">{{ row.time }}</span>
            <span role="cell" class="tabular-nums text-slate-200">{{ row.duration }}</span>
            <span role="cell"><StatusChip :label="row.meta.label" :tone="row.meta.tone" /></span>
            <span role="cell" class="flex items-center gap-3">
              <ConfidenceBar :value="row.confidence" :tone="row.meta.tone" height-class="h-1.5" class="max-w-[90px]" />
              <span class="text-xs font-bold tabular-nums">{{ row.confidence }}%</span>
            </span>
          </div>
        </template>
      </div>
    </div>

    <p class="mt-5 flex items-center gap-2 px-6 text-xs text-slate-200">
      <span class="text-brand-green"><Icon name="shield" :size="14" /></span>
      {{ t('common.onlyResultsSaved') }}
    </p>
  </section>
</template>
