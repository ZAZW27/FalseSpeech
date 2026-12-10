<script setup>
import { computed } from 'vue'
import { useI18n } from '@/assets/js/i18n'

// result: { label, tone: 'real' | 'fake' | 'uncertain', fake, real } or null
const props = defineProps({
  result: { type: Object, default: null },
  listening: { type: Boolean, default: false },
  analyzing: { type: Boolean, default: false },
  activeChunk: { type: Number, default: 0 },
  chunkElapsed: { type: Number, default: 0 },
  chunkTotal: { type: Number, default: 10 },
  chunkProgress: { type: Number, default: 0 },
  lastChunkBytes: { type: Number, default: 0 },
  statusText: { type: String, default: '' },
  statusWarn: { type: Boolean, default: false },
  size: { type: String, default: 'md', validator: (v) => ['md', 'xl'].includes(v) },
})

const { t } = useI18n()

const toneClass = {
  real: 'text-brand-green drop-shadow-[0_0_24px_rgba(183,216,148,0.28)]',
  fake: 'text-danger drop-shadow-[0_0_24px_rgba(255,150,161,0.3)]',
  uncertain: 'text-secondary',
}

const displayVerdict = computed(() => {
  if (!props.result?.label) {
    return props.listening || props.analyzing ? '...' : '-'
  }
  const key = `dashboard.verdicts.${props.result.label}`
  const localized = t(key)
  return localized !== key ? localized : props.result.label
})

const colorClass = computed(() => (props.result ? toneClass[props.result.tone] : 'text-slate-300'))

const probs = computed(() => {
  if (props.result) {
    return t('dashboard.fakeRealProbs', {
      fake: (props.result.fake * 100).toFixed(1),
      real: (props.result.real * 100).toFixed(1),
    })
  }
  if (props.analyzing) return t('dashboard.aiAnalyzingBadge')
  return props.listening ? t('dashboard.waitingFirstVerdict') : t('dashboard.waitingForAudio')
})

const chunkStatusLine = computed(() => {
  if (props.lastChunkBytes > 0) {
    const formatted = props.lastChunkBytes.toLocaleString()
    return props.statusWarn
      ? t('dashboard.silenceWarning', { bytes: formatted })
      : t('dashboard.chunkProcessed', { bytes: formatted })
  }
  return props.statusText
})
</script>

<template>
  <div class="mx-auto flex w-full max-w-[520px] flex-col items-center text-center" aria-live="polite">
    <!-- Live Status Badges: Active Recording & AI Inference Spinner -->
    <div class="mb-4 flex flex-wrap items-center justify-center gap-2">
      <!-- Active Recording Pill -->
      <span
        v-if="listening"
        class="inline-flex items-center gap-2 rounded-full border border-danger/50 bg-danger/15 px-3.5 py-1 text-xs font-bold text-slate-100 shadow-[0_0_18px_rgba(255,150,161,0.2)]"
      >
        <span class="size-2 animate-ping rounded-full bg-danger" aria-hidden="true" />
        <span class="tabular-nums">
          {{
            t('dashboard.recChunkStatus', {
              chunk: activeChunk || 1,
              elapsed: Number(chunkElapsed || 0).toFixed(1),
              total: chunkTotal,
            })
          }}
        </span>
      </span>

      <!-- Active AI Inference Spinner Pill -->
      <span
        v-if="analyzing"
        class="inline-flex items-center gap-2 rounded-full border border-brand-green/60 bg-brand-green/15 px-3.5 py-1 text-xs font-bold text-secondary shadow-[0_0_20px_rgba(183,216,148,0.25)]"
      >
        <svg
          class="size-3.5 animate-spin text-brand-green"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-opacity="0.25" stroke-width="3" />
          <path
            d="M21 12a9 9 0 0 0-9-9"
            stroke="currentColor"
            stroke-width="3"
            stroke-linecap="round"
          />
        </svg>
        <span>{{ t('dashboard.aiAnalyzingBadge') }}</span>
      </span>

      <!-- Idle Ready Pill -->
      <span
        v-if="!listening && !analyzing"
        class="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/[0.06] px-3 py-1 text-xs font-semibold text-slate-200"
      >
        <span class="size-2 rounded-full bg-brand-green/80" aria-hidden="true" />
        <span>{{ t('dashboard.aiReadyIdle') }}</span>
      </span>
    </div>

    <!-- Verdict Headline -->
    <p
      :class="[
        'font-extrabold tracking-wide transition-colors duration-300',
        colorClass,
        size === 'xl' ? 'text-4xl sm:text-5xl' : 'text-3xl sm:text-4xl',
      ]"
    >
      {{ displayVerdict }}
    </p>

    <!-- Probability / Guidance Subtitle -->
    <p class="mt-3 text-sm font-medium text-slate-200">{{ probs }}</p>

    <!-- Live Chunk Recording Progress Bar -->
    <div v-if="listening" class="mt-4 w-full max-w-[340px]">
      <div
        class="h-1.5 w-full overflow-hidden rounded-full border border-white/10 bg-white/10"
        role="progressbar"
        :aria-valuenow="chunkProgress"
        aria-valuemin="0"
        aria-valuemax="100"
      >
        <div
          class="h-full rounded-full bg-gradient-to-r from-brand-green to-secondary transition-[width] duration-100 ease-linear"
          :style="{ width: `${chunkProgress}%` }"
        />
      </div>
    </div>

    <!-- Last Chunk Byte / Silence Feedback -->
    <p
      v-if="chunkStatusLine"
      :class="[
        'mt-2.5 text-xs',
        statusWarn ? 'font-semibold text-amber-200' : 'text-slate-300',
      ]"
    >
      {{ chunkStatusLine }}
    </p>
  </div>
</template>
