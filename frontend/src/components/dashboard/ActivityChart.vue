<script setup>
import { computed } from 'vue'
import { useI18n } from '@/assets/js/i18n'
import { buildWeekly } from '@/assets/js/historyStats'

const props = defineProps({
  history: { type: Array, default: () => [] },
})

const { lang, t } = useI18n()
const BAR_MAX_PX = 140

const days = computed(() => {
  void lang.value
  const week = buildWeekly(props.history)
  const max = Math.max(1, ...week.map((day) => day.count))
  return week.map((day) => ({
    ...day,
    height: day.count === 0 ? 6 : Math.max(10, Math.round((day.count / max) * BAR_MAX_PX)),
  }))
})
</script>

<template>
  <section
    class="rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 p-6 shadow-[0_12px_30px_rgba(0,0,0,0.22)]"
  >
    <header class="flex items-start justify-between gap-3">
      <div>
        <h2 class="text-lg font-extrabold text-white">{{ t('dashboard.weekly.title') }}</h2>
        <p class="mt-1 text-xs font-medium text-slate-200">{{ t('dashboard.weekly.subtitle') }}</p>
      </div>
      <span class="rounded-full border border-white/20 bg-white/[0.08] px-3 py-1.5 text-xs font-semibold text-slate-100">
        {{ t('dashboard.weekly.last7Days') }}
      </span>
    </header>

    <div class="mt-8 flex items-end justify-between gap-2">
      <div v-for="day in days" :key="day.key" class="flex min-w-0 flex-1 flex-col items-center gap-2">
        <span :class="['text-xs tabular-nums', day.isToday ? 'font-bold text-white' : 'font-medium text-slate-200']">
          {{ day.count }}
        </span>
        <div
          :class="[
            'w-full max-w-[34px] rounded-t-lg rounded-b-md transition-all duration-500',
            day.isToday ? 'bg-brand-green shadow-[0_0_14px_rgba(183,216,148,0.3)]' : 'bg-brand-green/55',
            day.count === 0 ? 'opacity-40' : '',
          ]"
          :style="{ height: `${day.height}px` }"
        />
        <span :class="['text-xs', day.isToday ? 'font-bold text-white' : 'font-medium text-slate-200']">
          {{ day.label }}
        </span>
      </div>
    </div>
  </section>
</template>
