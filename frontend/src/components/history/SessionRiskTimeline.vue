<script setup>
import { computed, ref } from 'vue'
import { useI18n } from '@/assets/js/i18n'
import { ratioToPercent } from '@/assets/js/format'

const props = defineProps({
  segments: { type: Array, default: () => [] },
  selectedChunkId: { type: [Number, String], default: null },
})

defineEmits(['select-chunk'])
const { t } = useI18n()

const hoveredIdx = ref(null)

const points = computed(() => {
  const list = props.segments || []
  const n = list.length
  if (!n) return []

  const w = 640
  const h = 104
  const padX = 18
  const padTop = 14
  const padBottom = 14
  const innerW = w - padX * 2
  const innerH = h - padTop - padBottom

  return list.map((seg, idx) => {
    const pct = ratioToPercent(seg.fake_prob)
    const x = n === 1 ? w / 2 : padX + (idx / (n - 1)) * innerW
    const y = padTop + (1 - pct / 100) * innerH
    return {
      idx,
      key: seg.id ?? seg.offset,
      offset: seg.offset,
      pct,
      isFake: Boolean(seg.is_fake),
      recordedAt: seg.recorded_at,
      durationS: seg.duration_s,
      x,
      y,
      barBottom: padTop + innerH,
      barHeight: Math.max(4, (pct / 100) * innerH),
    }
  })
})

const barWidth = computed(() => {
  const n = points.value.length
  if (n <= 1) return 26
  return Math.max(4, Math.min(22, Math.floor(460 / n)))
})

const polylinePoints = computed(() => points.value.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' '))

const areaPath = computed(() => {
  const pts = points.value
  if (pts.length < 2) return ''
  const first = pts[0]
  const last = pts[pts.length - 1]
  const line = pts.map((p) => `L ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ')
  return `M ${first.x.toFixed(1)} ${first.barBottom} ${line} L ${last.x.toFixed(1)} ${last.barBottom} Z`
})

const activePoint = computed(() => {
  if (hoveredIdx.value !== null && points.value[hoveredIdx.value]) {
    return points.value[hoveredIdx.value]
  }
  if (props.selectedChunkId !== null) {
    const found = points.value.find((p) => p.key === props.selectedChunkId)
    if (found) return found
  }
  return null
})

const peakPoint = computed(() => {
  if (!points.value.length) return null
  return points.value.reduce((best, cur) => (cur.pct > best.pct ? cur : best), points.value[0])
})

const formatTime = (iso) => {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}
</script>

<template>
  <div v-if="points.length" class="mt-3.5 rounded-xl border border-white/15 bg-back-prime/75 p-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">
          {{ t('history.timeline.title') }}
        </p>
        <p class="mt-0.5 text-xs text-slate-200">
          <template v-if="activePoint">
            <span class="font-bold text-white">
              {{ t('history.timeline.chunkLabel', { offset: activePoint.offset }) }}
            </span>
            <span v-if="formatTime(activePoint.recordedAt)" class="text-slate-300">
              &bull; {{ formatTime(activePoint.recordedAt) }}
            </span>
            <span class="text-slate-300"> &bull; </span>
            <span :class="activePoint.isFake ? 'font-bold text-danger' : 'font-bold text-brand-green'">
              {{
                t('history.timeline.aiRiskReadout', {
                  pct: activePoint.pct,
                  verdict: activePoint.isFake ? t('history.item.chipAi') : t('history.item.chipHuman'),
                })
              }}
            </span>
          </template>
          <template v-else-if="peakPoint">
            {{ t('history.timeline.peakAt') }}
            <span class="font-bold text-white">
              {{ t('history.timeline.chunkLabel', { offset: peakPoint.offset }) }}
            </span>
            {{ t('history.timeline.hoverInspect', { pct: peakPoint.pct }) }}
          </template>
        </p>
      </div>

      <div class="flex items-center gap-3 text-[11px] font-medium text-slate-200">
        <span class="inline-flex items-center gap-1.5">
          <span class="size-2 rounded-full bg-danger" />
          {{ t('history.timeline.legendAi') }}
        </span>
        <span class="inline-flex items-center gap-1.5">
          <span class="size-2 rounded-full bg-brand-green" />
          {{ t('history.timeline.legendHuman') }}
        </span>
      </div>
    </div>

    <div class="mt-3 w-full">
      <svg
        viewBox="0 0 640 104"
        class="h-[104px] w-full overflow-visible"
        role="img"
        :aria-label="t('history.timeline.title')"
      >
        <defs>
          <linearGradient id="fs-risk-area" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#B7D894" stop-opacity="0.24" />
            <stop offset="100%" stop-color="#B7D894" stop-opacity="0.01" />
          </linearGradient>
        </defs>

        <line
          x1="14"
          y1="52"
          x2="626"
          y2="52"
          stroke="rgba(255,255,255,0.22)"
          stroke-dasharray="4 4"
          stroke-width="1"
        />
        <text x="624" y="47" text-anchor="end" fill="#cbd5e1" font-size="9">
          {{ t('history.timeline.threshold') }}
        </text>

        <line x1="14" y1="90" x2="626" y2="90" stroke="rgba(255,255,255,0.12)" stroke-width="1" />

        <path v-if="areaPath" :d="areaPath" fill="url(#fs-risk-area)" />

        <g v-for="pt in points" :key="`bar-${pt.key}`">
          <rect
            :x="pt.x - barWidth / 2"
            :y="pt.barBottom - pt.barHeight"
            :width="barWidth"
            :height="pt.barHeight"
            rx="3"
            :fill="pt.isFake ? 'rgba(255, 150, 161, 0.5)' : 'rgba(183, 216, 148, 0.4)'"
            :opacity="hoveredIdx === null || hoveredIdx === pt.idx ? 1 : 0.45"
            class="cursor-pointer transition-opacity duration-150"
            @mouseenter="hoveredIdx = pt.idx"
            @mouseleave="hoveredIdx = null"
            @click="$emit('select-chunk', pt.key)"
          />
        </g>

        <polyline
          v-if="points.length > 1"
          :points="polylinePoints"
          fill="none"
          stroke="rgba(241, 245, 249, 0.78)"
          stroke-width="1.75"
          stroke-linejoin="round"
          stroke-linecap="round"
          class="pointer-events-none"
        />

        <g v-for="pt in points" :key="`dot-${pt.key}`">
          <circle
            :cx="pt.x"
            :cy="pt.y"
            :r="hoveredIdx === pt.idx || selectedChunkId === pt.key ? 5.5 : 3.5"
            :fill="pt.isFake ? '#ff96a1' : '#B7D894'"
            stroke="#202734"
            stroke-width="1.5"
            class="cursor-pointer transition-all duration-150"
            @mouseenter="hoveredIdx = pt.idx"
            @mouseleave="hoveredIdx = null"
            @click="$emit('select-chunk', pt.key)"
          />
        </g>
      </svg>

      <div class="mt-1 flex items-center justify-between text-[10px] font-medium tabular-nums text-slate-300">
        <span>{{ t('history.timeline.chunkLabel', { offset: points[0].offset }) }}</span>
        <span v-if="points.length > 2">
          {{ t('history.timeline.chunkLabel', { offset: points[Math.floor(points.length / 2)].offset }) }}
        </span>
        <span v-if="points.length > 1">
          {{ t('history.timeline.chunkLabel', { offset: points[points.length - 1].offset }) }}
        </span>
      </div>
    </div>
  </div>
</template>
