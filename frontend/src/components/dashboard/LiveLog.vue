<script setup>
import { nextTick, ref, watch } from 'vue'
import { useI18n } from '@/assets/js/i18n'

const props = defineProps({
  logs: { type: Array, default: () => [] },
  listening: { type: Boolean, default: false },
})

const { t } = useI18n()
const scroller = ref(null)

watch(
  () => props.logs.length,
  async () => {
    await nextTick()
    if (scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight
  },
)

const toneClass = {
  fake: 'text-danger',
  real: 'text-brand-green',
  warn: 'text-amber-200',
  muted: 'text-slate-200',
}
</script>

<template>
  <section class="flex flex-col overflow-hidden rounded-3xl border border-white/20 bg-[#0d1118] shadow-inner">
    <header class="flex items-center justify-between border-b border-white/15 px-5 py-3">
      <h2 class="font-mono text-xs font-bold uppercase tracking-[0.2em] text-slate-200">
        {{ t('dashboard.liveLog.title') }}
      </h2>
      <span class="flex items-center gap-2 font-mono text-xs font-semibold text-slate-200">
        <span :class="['size-2 rounded-full', listening ? 'animate-pulse bg-brand-green' : 'bg-slate-400']" />
        {{ listening ? t('dashboard.liveLog.live') : t('dashboard.liveLog.idle') }}
      </span>
    </header>

    <div
      ref="scroller"
      class="h-[240px] overflow-y-auto px-5 py-4 font-mono text-xs leading-6 xl:h-[280px]"
      role="log"
      aria-live="off"
      tabindex="0"
    >
      <p v-if="!logs.length" class="text-slate-300">{{ t('dashboard.liveLog.waiting') }}</p>

      <p v-for="log in logs" :key="log.id" class="whitespace-pre-wrap break-words">
        <span class="text-slate-400">[{{ log.time }}]</span>
        <span :class="toneClass[log.tone] ?? toneClass.muted"> {{ log.text }}</span>
      </p>
    </div>
  </section>
</template>
