<script setup>
import ConfidenceBar from '@/components/ui/charts/ConfidenceBar.vue'
import { getTone } from '@/assets/js/tone'
import { useI18n } from '@/assets/js/i18n'

defineProps({
  result: { type: Object, required: true },
})

const { t } = useI18n()
</script>

<template>
  <article
    class="w-full rounded-2xl border border-white/20 bg-white/[0.06] p-6 shadow-[0_20px_40px_rgba(0,0,0,0.35)] backdrop-blur-md transition-colors duration-200 hover:border-brand-green/40"
  >
    <p class="text-[11px] font-bold uppercase tracking-[0.2em] text-slate-200">
      {{ t('hero.liveAnalysis') }}
    </p>

    <div class="mt-4 flex items-end gap-4">
      <span
        :class="[
          'text-4xl font-extrabold leading-none md:text-[50px]',
          getTone(result.tone).text,
        ]"
      >
        {{ result.verdict }}
      </span>
      <span class="pb-1 text-sm font-semibold text-white">{{ result.label }}</span>
    </div>

    <div class="mt-6 flex items-center justify-between text-xs font-medium text-slate-200">
      <span>{{ t('hero.confidence') }}</span>
      <span class="font-bold text-white">{{ result.confidence }}%</span>
    </div>
    <ConfidenceBar :value="result.confidence" :tone="result.tone" class="mt-3" />
  </article>
</template>
