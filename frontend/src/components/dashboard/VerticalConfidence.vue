<script setup>
import { computed } from 'vue'
import { useI18n } from '@/assets/js/i18n'

const props = defineProps({
  fake: { type: Number, default: null },
  real: { type: Number, default: null },
})

const { t } = useI18n()

const toPercent = (value) =>
  value === null || !Number.isFinite(value) ? null : Math.round(Math.min(1, Math.max(0, value)) * 100)

const bars = computed(() => [
  {
    id: 'fake',
    label: t('dashboard.confidenceCard.fake'),
    percent: toPercent(props.fake),
    textClass: 'text-danger',
    fillClass: 'bg-gradient-to-t from-red-400 to-red-300',
  },
  {
    id: 'real',
    label: t('dashboard.confidenceCard.real'),
    percent: toPercent(props.real),
    textClass: 'text-brand-green',
    fillClass: 'bg-gradient-to-t from-brand-green to-secondary',
  },
])
</script>

<template>
  <section class="flex flex-col rounded-3xl border border-white/15 bg-back-secondary/45 p-6">
    <h2 class="text-lg font-extrabold text-white">{{ t('dashboard.confidenceCard.title') }}</h2>
    <p class="mt-1 text-xs font-medium text-slate-200">{{ t('dashboard.confidenceCard.subtitle') }}</p>

    <div class="mt-4 flex flex-1 items-end justify-center gap-10 sm:gap-16">
      <div v-for="bar in bars" :key="bar.id" class="flex flex-col items-center gap-3">
        <span :class="['text-2xl font-extrabold tabular-nums', bar.textClass]">
          {{ bar.percent === null ? '--' : `${bar.percent}%` }}
        </span>

        <div
          class="relative h-40 w-12 overflow-hidden rounded-2xl bg-white/10"
          role="progressbar"
          :aria-label="bar.label"
          :aria-valuenow="bar.percent ?? 0"
          aria-valuemin="0"
          aria-valuemax="100"
        >
          <div
            :class="['absolute inset-x-0 bottom-0 rounded-2xl transition-all duration-500 ease-out', bar.fillClass]"
            :style="{ height: `${bar.percent ?? 0}%` }"
          />
        </div>

        <span class="text-sm font-semibold text-slate-100">{{ bar.label }}</span>
      </div>
    </div>
  </section>
</template>
