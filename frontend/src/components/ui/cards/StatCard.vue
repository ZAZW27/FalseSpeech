<script setup>
import Icon from '@/components/ui/icons/Icon.vue'
import ConfidenceBar from '@/components/ui/charts/ConfidenceBar.vue'

defineProps({
  icon: { type: String, required: true },
  label: { type: String, required: true },
  value: { type: [String, Number], required: true },
  sub: { type: String, default: '' },
  tone: { type: String, default: 'blue', validator: (v) => ['blue', 'cyan', 'danger', 'success'].includes(v) },
  progress: { type: Number, default: null },
})

const iconTiles = {
  blue: 'bg-white/10 text-secondary border border-white/15',
  cyan: 'bg-cyan-400/15 text-cyan-200 border border-cyan-400/30',
  danger: 'bg-danger/15 text-danger border border-danger/30',
  success: 'bg-brand-green/15 text-brand-green border border-brand-green/35',
}
</script>

<template>
  <article
    class="flex flex-col rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 p-5 shadow-[0_10px_28px_rgba(0,0,0,0.2)] transition-colors duration-200 hover:border-brand-green/40 sm:p-6"
  >
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
      <span :class="['flex size-[38px] shrink-0 items-center justify-center rounded-xl', iconTiles[tone]]">
        <Icon :name="icon" :size="18" />
      </span>
      <p class="text-sm font-semibold text-slate-100">{{ label }}</p>
    </div>

    <p class="mt-5 text-3xl font-extrabold leading-none text-white sm:text-[36px]">{{ value }}</p>

    <p v-if="sub" class="mt-3.5 text-xs font-medium text-slate-200">{{ sub }}</p>
    <ConfidenceBar v-if="progress !== null" :value="progress" tone="success" class="mt-3" />
  </article>
</template>
