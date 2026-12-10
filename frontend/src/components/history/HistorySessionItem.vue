<script setup>
import { computed, ref, watch } from 'vue'
import { authFetch } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { formatDateTime, formatSessionDuration, ratioToPercent } from '@/assets/js/format'
import { getVerdictMeta } from '@/assets/js/historyStats'
import ConfidenceBar from '@/components/ui/charts/ConfidenceBar.vue'
import StatusChip from '@/components/ui/badges/StatusChip.vue'
import SessionRiskTimeline from '@/components/history/SessionRiskTimeline.vue'

const props = defineProps({
  session: { type: Object, required: true },
  expanded: { type: Boolean, default: false },
  selected: { type: Boolean, default: false },
  segments: { type: Array, default: null },
  loadingSegments: { type: Boolean, default: false },
})

const emit = defineEmits(['toggle', 'toggle-select', 'save-meta', 'delete', 'open-export'])
const { lang, t } = useI18n()

const editingMeta = ref(false)
const draftTitle = ref('')
const draftNotes = ref('')
const savingMeta = ref(false)
const confirmDelete = ref(false)
const copied = ref(false)
const sharing = ref(false)
const shareUrl = ref('')
const shareCopied = ref(false)
const chunkFilter = ref('all')
const selectedChunkId = ref(null)

const createShareLink = async () => {
  if (sharing.value) return
  sharing.value = true
  try {
    const res = await authFetch(`/api/history/${encodeURIComponent(props.session.session_id)}/share`, {
      method: 'POST',
    })
    if (!res.ok) throw new Error('Share link failed')
    const data = await res.json()
    const fullUrl = `${window.location.origin}${data.share_path}`
    shareUrl.value = fullUrl
    try {
      await navigator.clipboard.writeText(fullUrl)
      shareCopied.value = true
      setTimeout(() => {
        shareCopied.value = false
      }, 2500)
    } catch {}
  } finally {
    sharing.value = false
  }
}

const selectChunkFromTimeline = (chunkKey) => {
  selectedChunkId.value = selectedChunkId.value === chunkKey ? null : chunkKey
  if (chunkFilter.value !== 'all') chunkFilter.value = 'all'
}

const meta = computed(() => {
  void lang.value
  return getVerdictMeta(props.session.verdict)
})
const fakePercent = computed(() => ratioToPercent(props.session.fake_ratio))
const peakPercent = computed(() => ratioToPercent(props.session.max_fake_prob ?? props.session.fake_ratio))
const displayTitle = computed(
  () =>
    (props.session.title || '').trim() ||
    t('history.item.sessionFallback', { id: props.session.session_id }),
)
const isLongTitle = computed(() => displayTitle.value.length > 36)
const dateLabel = computed(() => {
  void lang.value
  return formatDateTime(props.session.started_at)
})

const verdictBorderStyle = computed(() => {
  const isDanger = meta.value.tone === 'danger'
  const pct = isDanger ? Math.min(100, Math.max(0, fakePercent.value)) : Math.min(100, Math.max(0, 100 - fakePercent.value))
  const color = isDanger ? '#ff96a1' : '#B7D894'
  return {
    background: `linear-gradient(to right, ${color} ${pct}%, rgba(255, 255, 255, 0.22) ${pct}%)`,
  }
})
const durationLabel = computed(() => {
  void lang.value
  return formatSessionDuration(props.session.duration)
})
const sourceLabel = computed(() => String(props.session.source || 'web').toUpperCase())

const filteredSegments = computed(() => {
  const list = props.segments || []
  if (chunkFilter.value === 'fake') return list.filter((s) => s.is_fake)
  if (chunkFilter.value === 'real') return list.filter((s) => !s.is_fake)
  return list
})

watch(
  () => props.session,
  (s) => {
    if (!editingMeta.value) {
      draftTitle.value = s?.title || ''
      draftNotes.value = s?.notes || ''
    }
  },
  { immediate: true },
)

const startEdit = () => {
  draftTitle.value = props.session.title || ''
  draftNotes.value = props.session.notes || ''
  editingMeta.value = true
}

const cancelEdit = () => {
  editingMeta.value = false
}

const submitMeta = async () => {
  savingMeta.value = true
  try {
    await emit('save-meta', {
      sessionId: props.session.session_id,
      title: draftTitle.value,
      notes: draftNotes.value,
    })
    editingMeta.value = false
  } finally {
    savingMeta.value = false
  }
}

const copySummary = async () => {
  const lines = [
    `False Speech HR Voice Verification Summary`,
    `Session: ${displayTitle.value} (#${props.session.session_id})`,
    `Date: ${dateLabel.value} | Duration: ${durationLabel.value} | Source: ${sourceLabel.value}`,
    `Verdict: ${meta.value.label.toUpperCase()} | Avg AI Risk: ${fakePercent.value}% (Peak: ${peakPercent.value}%)`,
    `Chunks: ${props.session.total_chunks} total (${props.session.fake_count} AI flagged, ${props.session.real_count} Human verified)`,
  ]
  if (props.session.notes) lines.push(`${t('history.item.hrNotesPrefix')} ${props.session.notes}`)
  try {
    await navigator.clipboard.writeText(lines.join('\n'))
    copied.value = true
    setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch {}
}

const formatChunkTime = (iso) => {
  if (!iso) return '-'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return '-'
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}
</script>

<template>
  <article
    :class="[
      'rounded-2xl border bg-back-secondary/45 transition-all duration-200',
      selected
        ? 'border-brand-green/75 bg-back-secondary/65 shadow-[0_8px_24px_rgba(183,216,148,0.12)]'
        : expanded
          ? 'border-white/30 bg-back-secondary/60'
          : 'border-white/15 hover:border-brand-green/45',
    ]"
  >
    <!-- Session Summary Header -->
    <div
      class="flex w-full cursor-pointer flex-col gap-3 px-5 py-4 text-left transition hover:bg-white/[0.03] lg:flex-row lg:items-center lg:justify-between lg:gap-5"
      role="button"
      tabindex="0"
      :aria-expanded="expanded"
      @click="$emit('toggle', session.session_id)"
      @keydown.enter.prevent="$emit('toggle', session.session_id)"
    >
      <div class="flex min-w-0 flex-1 items-start gap-3.5 lg:items-center">
        <label
          class="relative mt-1 flex shrink-0 cursor-pointer items-center lg:mt-0"
          :aria-label="displayTitle"
          @click.stop
        >
          <input
            type="checkbox"
            :checked="selected"
            class="peer size-4 cursor-pointer appearance-none rounded border-2 border-white/40 bg-back-prime transition hover:border-brand-green checked:border-brand-green checked:bg-brand-green"
            @change="$emit('toggle-select', session.session_id)"
          />
          <svg
            viewBox="0 0 12 12"
            class="pointer-events-none absolute left-0.5 top-0.5 size-3 text-back-prime opacity-0 transition peer-checked:opacity-100"
            fill="none"
            stroke="currentColor"
            stroke-width="2.2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M2.5 6.5L5 9L9.5 3.5" />
          </svg>
        </label>

        <span
          :class="[
            'mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-xl border border-white/15 bg-back-prime/85 text-slate-200 transition-transform duration-300 lg:mt-0',
            expanded ? 'rotate-180 border-brand-green/50 text-white' : '',
          ]"
          aria-hidden="true"
        >
          <svg viewBox="0 0 20 20" class="size-4 fill-current">
            <path
              fill-rule="evenodd"
              d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z"
              clip-rule="evenodd"
            />
          </svg>
        </span>

        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="rounded-md bg-white/12 px-1.5 py-0.5 text-[10px] font-bold tabular-nums text-slate-100">
              #{{ session.session_id }}
            </span>
            <span
              class="rounded-md border border-white/15 bg-back-prime/75 px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-slate-200"
            >
              {{ sourceLabel }}
            </span>
            <span
              v-if="session.notes"
              class="rounded-md border border-brand-green/45 bg-brand-green/15 px-1.5 py-0.5 text-[10px] font-bold text-secondary"
            >
              {{ t('history.item.hrNoteBadge') }}
            </span>
          </div>

          <div class="group/title relative mt-1 min-w-0">
            <h3 :title="displayTitle" class="truncate text-sm font-extrabold text-white sm:text-base">
              {{ displayTitle }}
            </h3>
            <div
              v-if="isLongTitle"
              class="pointer-events-none absolute bottom-full left-0 z-30 mb-1.5 hidden max-w-[460px] rounded-xl border border-white/25 bg-back-prime px-3 py-1.5 text-xs font-semibold text-white shadow-xl group-hover/title:block"
            >
              {{ displayTitle }}
            </div>
          </div>

          <div class="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs font-medium text-slate-200">
            <span>{{ dateLabel }}</span>
            <span aria-hidden="true">&bull;</span>
            <span class="tabular-nums">{{ durationLabel }}</span>
            <span aria-hidden="true">&bull;</span>
            <span class="tabular-nums font-bold text-white">
              {{ t('history.item.chunksSummary', { total: session.total_chunks }) }}
              <span class="font-medium text-slate-200">
                {{ t('history.item.aiHumanCounts', { ai: session.fake_count, human: session.real_count }) }}
              </span>
            </span>
          </div>
        </div>
      </div>

      <div class="flex shrink-0 flex-col items-end gap-1.5 pl-11 lg:pl-0">
        <div class="text-right tabular-nums leading-tight">
          <p class="text-xs font-extrabold text-white">{{ t('history.item.aiPct', { pct: fakePercent }) }}</p>
          <p class="text-[11px] font-medium text-slate-200">{{ t('history.item.peakPct', { pct: peakPercent }) }}</p>
        </div>

        <span class="inline-flex rounded-full p-[2px]" :style="verdictBorderStyle">
          <span
            class="inline-flex items-center gap-2 whitespace-nowrap rounded-full bg-back-prime px-3 py-1 text-xs font-bold text-white"
          >
            <span :class="['size-1.5 rounded-full', meta.tone === 'danger' ? 'bg-danger' : 'bg-brand-green']" />
            {{ meta.label }}
          </span>
        </span>
      </div>
    </div>

    <!-- Dropdown Body -->
    <div
      :class="[
        'grid transition-[grid-template-rows,opacity] duration-500 ease-[cubic-bezier(0.22,1,0.36,1)]',
        expanded ? 'grid-rows-[1fr] opacity-100' : 'pointer-events-none grid-rows-[0fr] opacity-0',
      ]"
    >
      <div class="overflow-hidden">
        <div class="border-t border-white/15 bg-back-prime/55 px-5 py-4">
          <!-- HR Toolbar -->
          <div class="flex flex-col gap-3 border-b border-white/15 pb-4 lg:flex-row lg:items-start lg:justify-between">
            <div class="min-w-0 flex-1">
              <div v-if="!editingMeta" class="flex flex-col gap-1">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="text-[11px] font-bold uppercase tracking-wider text-slate-200">
                    {{ t('history.item.candidateLabel') }}
                  </span>
                  <span class="text-xs font-bold text-white">{{ displayTitle }}</span>
                  <button
                    type="button"
                    class="cursor-pointer rounded-md border border-white/25 bg-white/[0.06] px-2.5 py-0.5 text-[11px] font-bold text-white transition hover:border-brand-green/60 hover:bg-white/15"
                    @click="startEdit"
                  >
                    {{ t('history.item.editLabelNotes') }}
                  </button>
                </div>
                <p v-if="session.notes" class="mt-0.5 text-xs leading-relaxed text-slate-100">
                  <span class="font-bold text-slate-200">{{ t('history.item.hrNotesPrefix') }}</span> {{ session.notes }}
                </p>
                <p v-else class="text-xs italic text-slate-300">
                  {{ t('history.item.noHrNotes') }}
                </p>
              </div>

              <form v-else class="flex flex-col gap-2.5 rounded-xl border border-white/20 bg-back-prime/85 p-3" @submit.prevent="submitMeta">
                <div class="grid gap-2.5 sm:grid-cols-2">
                  <div>
                    <label class="text-[10px] font-bold uppercase tracking-wider text-slate-200">
                      {{ t('history.item.formTitleLabel') }}
                    </label>
                    <input
                      v-model="draftTitle"
                      type="text"
                      maxlength="160"
                      :placeholder="t('history.item.formTitlePlaceholder')"
                      class="mt-1 h-9 w-full rounded-lg border border-white/20 bg-white/[0.06] px-3 text-xs text-white placeholder:text-slate-400 focus:border-brand-green focus:outline-none"
                    />
                  </div>
                  <div>
                    <label class="text-[10px] font-bold uppercase tracking-wider text-slate-200">
                      {{ t('history.item.formNotesLabel') }}
                    </label>
                    <input
                      v-model="draftNotes"
                      type="text"
                      maxlength="2000"
                      :placeholder="t('history.item.formNotesPlaceholder')"
                      class="mt-1 h-9 w-full rounded-lg border border-white/20 bg-white/[0.06] px-3 text-xs text-white placeholder:text-slate-400 focus:border-brand-green focus:outline-none"
                    />
                  </div>
                </div>
                <div class="flex items-center justify-end gap-2">
                  <button
                    type="button"
                    class="cursor-pointer rounded-lg border border-white/20 px-3 py-1.5 text-xs font-semibold text-slate-200 transition hover:bg-white/10 hover:text-white"
                    @click="cancelEdit"
                  >
                    {{ t('common.cancel') }}
                  </button>
                  <button
                    type="submit"
                    :disabled="savingMeta"
                    class="cursor-pointer rounded-lg bg-gradient-to-r from-[#E0F8C7] to-[#B7D894] px-3.5 py-1.5 text-xs font-extrabold text-back-prime transition hover:brightness-108 disabled:opacity-50"
                  >
                    {{ savingMeta ? t('common.saving') : t('common.save') }}
                  </button>
                </div>
              </form>
            </div>

            <!-- Action Buttons -->
            <div class="flex flex-wrap items-center gap-2">
              <button
                type="button"
                class="cursor-pointer rounded-lg border border-white/20 bg-white/[0.06] px-3 py-1.5 text-xs font-bold text-white transition hover:-translate-y-0.5 hover:border-brand-green/55 hover:bg-white/15"
                @click="copySummary"
              >
                {{ copied ? t('history.item.copied') : t('history.item.copySummary') }}
              </button>

              <button
                type="button"
                :disabled="sharing"
                class="cursor-pointer rounded-lg border border-white/20 bg-white/[0.06] px-3 py-1.5 text-xs font-bold text-white transition hover:-translate-y-0.5 hover:border-brand-green/55 hover:bg-white/15 disabled:opacity-45"
                @click="createShareLink"
              >
                {{
                  sharing
                    ? t('history.signing')
                    : shareCopied
                      ? t('history.item.linkCopied')
                      : t('history.item.shareLink')
                }}
              </button>

              <a
                v-if="shareUrl"
                :href="shareUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="rounded-lg border border-white/25 bg-white/10 px-2.5 py-1.5 text-xs font-bold text-white transition hover:bg-white/20"
              >
                {{ t('common.open') }}
              </a>

              <button
                type="button"
                class="cursor-pointer rounded-lg border border-brand-green/55 bg-[#2f6b5e] px-3 py-1.5 text-xs font-bold text-white transition hover:-translate-y-0.5 hover:bg-[#387c6d]"
                @click="$emit('open-export', { sessionId: session.session_id, title: displayTitle })"
              >
                {{ t('history.item.export') }}
              </button>

              <template v-if="!confirmDelete">
                <button
                  type="button"
                  class="cursor-pointer rounded-lg border border-red-400/35 bg-red-500/15 px-3 py-1.5 text-xs font-bold text-red-200 transition hover:-translate-y-0.5 hover:border-red-400/70 hover:bg-red-500/28"
                  @click="confirmDelete = true"
                >
                  {{ t('common.delete') }}
                </button>
              </template>
              <template v-else>
                <button
                  type="button"
                  class="cursor-pointer rounded-lg bg-red-600 px-3 py-1.5 text-xs font-bold text-white transition hover:bg-red-500"
                  @click="$emit('delete', session.session_id); confirmDelete = false"
                >
                  {{ t('common.confirmDelete') }}
                </button>
                <button
                  type="button"
                  class="cursor-pointer rounded-lg border border-white/20 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-white/10"
                  @click="confirmDelete = false"
                >
                  {{ t('common.cancel') }}
                </button>
              </template>
            </div>
          </div>

          <!-- Session Risk Timeline Chart -->
          <SessionRiskTimeline
            v-if="!loadingSegments && segments && segments.length"
            :segments="segments"
            :selected-chunk-id="selectedChunkId"
            @select-chunk="selectChunkFromTimeline"
          />

          <!-- Chunks Section Header + Filter -->
          <div class="mt-4 flex flex-wrap items-center justify-between gap-2">
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">
              {{ t('history.item.recordedChunks', { count: filteredSegments.length }) }}
            </p>
            <div class="flex items-center gap-1 rounded-lg border border-white/15 bg-back-prime/85 p-0.5 text-[11px]">
              <button
                v-for="opt in [
                  { value: 'all', label: t('history.item.filterAll') },
                  { value: 'fake', label: t('history.item.filterAi') },
                  { value: 'real', label: t('history.item.filterHuman') },
                ]"
                :key="opt.value"
                type="button"
                :class="[
                  'cursor-pointer rounded-md px-2.5 py-1 font-bold transition',
                  chunkFilter === opt.value
                    ? 'bg-gradient-to-r from-[#E0F8C7] to-[#B7D894] text-back-prime'
                    : 'text-slate-200 hover:bg-white/10 hover:text-white',
                ]"
                @click="chunkFilter = opt.value"
              >
                {{ opt.label }}
              </button>
            </div>
          </div>

          <div v-if="loadingSegments" class="mt-3 flex flex-col gap-2">
            <div v-for="i in 3" :key="i" class="skeleton-shimmer h-10 w-full rounded-xl" />
          </div>

          <p v-else-if="!filteredSegments.length" class="mt-3 rounded-xl border border-white/15 bg-back-prime/55 px-4 py-6 text-center text-xs text-slate-200">
            {{ t('history.item.noChunksMatch') }}
          </p>

          <div v-else class="mt-3 overflow-x-auto rounded-xl border border-white/15 bg-back-prime/75">
            <table class="w-full min-w-[540px] text-left text-xs">
              <thead>
                <tr class="border-b border-white/15 text-[11px] font-bold uppercase tracking-wider text-slate-200">
                  <th class="px-4 py-2.5">{{ t('history.item.colChunk') }}</th>
                  <th class="px-4 py-2.5">{{ t('history.item.colTime') }}</th>
                  <th class="px-4 py-2.5">{{ t('history.item.colDuration') }}</th>
                  <th class="px-4 py-2.5">{{ t('history.item.colFakeProb') }}</th>
                  <th class="px-4 py-2.5">{{ t('history.item.colRealProb') }}</th>
                  <th class="px-4 py-2.5 text-right">{{ t('history.item.colVerdict') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="seg in filteredSegments"
                  :key="seg.id ?? seg.offset"
                  :class="[
                    'border-b border-white/10 transition last:border-b-0 hover:bg-white/[0.05]',
                    selectedChunkId === (seg.id ?? seg.offset) ? 'bg-white/[0.1]' : '',
                  ]"
                  @click="selectedChunkId = seg.id ?? seg.offset"
                >
                  <td class="px-4 py-2.5 tabular-nums text-slate-200">#{{ seg.offset }}</td>
                  <td class="px-4 py-2.5 tabular-nums text-slate-200">{{ formatChunkTime(seg.recorded_at) }}</td>
                  <td class="px-4 py-2.5 tabular-nums text-slate-200">
                    {{ seg.duration_s ? `${Number(seg.duration_s).toFixed(1)}s` : '-' }}
                  </td>
                  <td class="px-4 py-2.5">
                    <div class="flex items-center gap-2.5">
                      <ConfidenceBar
                        :value="ratioToPercent(seg.fake_prob)"
                        :tone="seg.is_fake ? 'danger' : 'success'"
                        height-class="h-1.5"
                        class="w-20"
                      />
                      <span class="font-bold tabular-nums text-white">{{ ratioToPercent(seg.fake_prob) }}%</span>
                    </div>
                  </td>
                  <td class="px-4 py-2.5 tabular-nums text-slate-200">
                    {{ ratioToPercent(seg.real_prob ?? (1 - seg.fake_prob)) }}%
                  </td>
                  <td class="px-4 py-2.5 text-right">
                    <StatusChip
                      :label="seg.is_fake ? t('history.item.chipAi') : t('history.item.chipHuman')"
                      :tone="seg.is_fake ? 'danger' : 'success'"
                    />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </article>
</template>
