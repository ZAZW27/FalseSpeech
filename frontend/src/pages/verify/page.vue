<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { API_BASE } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { formatDateTime, formatSessionDuration, ratioToPercent } from '@/assets/js/format'
import { getVerdictMeta } from '@/assets/js/historyStats'
import Icon from '@/components/ui/icons/Icon.vue'
import LanguageToggle from '@/components/ui/buttons/LanguageToggle.vue'
import StatusChip from '@/components/ui/badges/StatusChip.vue'
import ConfidenceBar from '@/components/ui/charts/ConfidenceBar.vue'
import SessionRiskTimeline from '@/components/history/SessionRiskTimeline.vue'

const route = useRoute()
const { t } = useI18n()

const report = ref(null)
const isLoading = ref(true)
const errorMessage = ref('')
const selectedChunkBySession = ref({})
const copiedHash = ref(false)

const sessionList = computed(() => {
  if (!report.value) return []
  if (Array.isArray(report.value.sessions) && report.value.sessions.length) return report.value.sessions
  return [report.value]
})

const toggleChunk = (sid, key) => {
  const cur = selectedChunkBySession.value[sid]
  selectedChunkBySession.value = { ...selectedChunkBySession.value, [sid]: cur === key ? null : key }
}

const formatChunkTime = (iso) => {
  if (!iso) return '-'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return '-'
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

const copyDigest = async () => {
  if (!report.value?.integrity_hash) return
  try {
    await navigator.clipboard.writeText(report.value.integrity_hash)
    copiedHash.value = true
    setTimeout(() => {
      copiedHash.value = false
    }, 2000)
  } catch {}
}

const printReport = () => {
  window.print()
}

const loadReport = async () => {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const token = encodeURIComponent(String(route.params.token || ''))
    const res = await fetch(`${API_BASE}/api/verify/${token}`)
    if (!res.ok) {
      let detail = t('verify.invalidLink')
      try {
        const body = await res.json()
        if (body?.detail) detail = body.detail
      } catch {}
      throw new Error(detail)
    }
    report.value = await res.json()
  } catch (err) {
    errorMessage.value = err?.message || t('verify.invalidLink')
  } finally {
    isLoading.value = false
  }
}

onMounted(loadReport)
</script>

<template>
  <div class="min-h-screen bg-back-prime px-4 py-8 text-slate-100 sm:px-6 lg:px-8">
    <div class="mx-auto flex max-w-4xl flex-col gap-5">
      <!-- Top Brand Bar -->
      <header class="flex flex-wrap items-center justify-between gap-4 border-b border-white/15 pb-5">
        <RouterLink to="/" class="flex items-center gap-2.5 text-lg font-extrabold text-white transition hover:text-brand-green">
          <Icon name="logo" :size="28" />
          <span>False Speech</span>
        </RouterLink>

        <div class="flex flex-wrap items-center gap-2.5">
          <LanguageToggle compact class="print:hidden" />
          <span class="rounded-full border border-brand-green/60 bg-[#2f6b5e] px-3 py-1 text-xs font-bold text-white">
            {{ t('verify.badge') }}
          </span>
          <button
            v-if="report"
            type="button"
            class="cursor-pointer rounded-xl border border-white/25 bg-white/[0.06] px-3.5 py-1.5 text-xs font-bold text-white transition hover:-translate-y-0.5 hover:border-brand-green/60 hover:bg-white/15 print:hidden"
            @click="printReport"
          >
            {{ t('verify.printPdf') }}
          </button>
        </div>
      </header>

      <!-- Loading -->
      <div v-if="isLoading" class="flex flex-col gap-4">
        <div class="skeleton-shimmer h-36 rounded-3xl" />
        <div class="skeleton-shimmer h-40 rounded-3xl" />
        <div class="skeleton-shimmer h-56 rounded-3xl" />
      </div>

      <!-- Error / Invalid Token -->
      <div
        v-else-if="errorMessage"
        class="rounded-3xl border border-red-400/40 bg-red-400/10 p-10 text-center"
        role="alert"
      >
        <h1 class="text-xl font-extrabold text-white">{{ t('verify.failedTitle') }}</h1>
        <p class="mt-2 text-sm text-red-200">{{ errorMessage }}</p>
        <RouterLink
          to="/"
          class="mt-6 inline-flex rounded-xl border border-white/25 bg-white/10 px-4 py-2 text-xs font-bold text-white transition hover:bg-white/20"
        >
          {{ t('verify.backHome') }}
        </RouterLink>
      </div>

      <!-- Verified Report Certificate -->
      <template v-else-if="report">
        <div
          v-if="sessionList.length > 1"
          class="rounded-2xl border border-white/15 bg-back-secondary/45 px-5 py-4 text-xs text-slate-200"
        >
          <p class="text-sm font-extrabold text-white">
            {{ t('verify.bundleTitle', { count: sessionList.length }) }}
          </p>
          <p class="mt-0.5 text-slate-200">
            {{ t('verify.preparedByBundle', { name: report.reviewed_by }) }}
          </p>
        </div>

        <div v-for="entry in sessionList" :key="entry.session_id" class="flex flex-col gap-5">
          <section class="rounded-3xl border border-white/15 bg-back-secondary/45 p-6">
            <div class="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">
                  {{ t('verify.certEyebrow') }}
                </p>
                <h1 class="mt-1 text-2xl font-extrabold text-white">
                  {{ entry.title }}
                  <span class="ml-1.5 text-sm font-semibold text-slate-200">#{{ entry.session_id }}</span>
                </h1>
                <div class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-200">
                  <span>
                    {{ t('verify.screened') }}
                    <strong class="text-white">{{ formatDateTime(entry.started_at) }}</strong>
                  </span>
                  <span>&bull;</span>
                  <span>
                    {{ t('verify.duration') }}
                    <strong class="tabular-nums text-white">{{ formatSessionDuration(entry.duration) }}</strong>
                  </span>
                  <span>&bull;</span>
                  <span>
                    {{ t('verify.source') }}
                    <strong class="uppercase text-white">{{ entry.source }}</strong>
                  </span>
                  <span>&bull;</span>
                  <span>
                    {{ t('verify.preparedBy') }}
                    <strong class="text-white">{{ entry.reviewed_by }}</strong>
                  </span>
                </div>
              </div>

              <div class="flex flex-col items-end gap-2">
                <StatusChip :label="getVerdictMeta(entry.verdict).label" :tone="getVerdictMeta(entry.verdict).tone" />
                <span class="text-xs font-bold tabular-nums text-white">
                  {{
                    t('verify.avgAiRisk', {
                      pct: ratioToPercent(entry.fake_ratio),
                      ai: entry.fake_count,
                      human: entry.real_count,
                    })
                  }}
                </span>
              </div>
            </div>

            <p v-if="entry.notes" class="mt-4 rounded-xl border border-white/15 bg-back-prime/70 px-4 py-3 text-xs leading-relaxed text-slate-100">
              <span class="font-bold text-slate-200">{{ t('verify.hrNotes') }}</span> {{ entry.notes }}
            </p>
          </section>

          <section
            v-if="entry.hr_brief"
            class="rounded-3xl border border-white/15 bg-back-secondary/45 p-6"
          >
            <div class="flex flex-wrap items-center justify-between gap-2">
              <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">{{ t('verify.hrRiskBrief') }}</p>
              <span
                :class="[
                  'rounded-full border px-2.5 py-0.5 text-[11px] font-bold uppercase',
                  entry.hr_brief.risk_level === 'High'
                    ? 'border-red-400/50 text-red-200'
                    : entry.hr_brief.risk_level === 'Moderate'
                      ? 'border-amber-400/50 text-amber-200'
                      : 'border-brand-green/50 text-brand-green',
                ]"
              >
                {{ t('verify.riskSuffix', { level: entry.hr_brief.risk_level }) }}
              </span>
            </div>
            <h2 class="mt-2 text-base font-extrabold text-white">{{ entry.hr_brief.headline }}</h2>
            <p class="mt-1.5 text-xs leading-relaxed text-slate-200">{{ entry.hr_brief.summary }}</p>
            <p class="mt-2 text-xs text-slate-100">
              <span class="font-bold text-slate-200">{{ t('verify.recommendedAction') }}</span>
              {{ entry.hr_brief.recommendation }}
            </p>
          </section>

          <section v-if="entry.segments && entry.segments.length" class="rounded-3xl border border-white/15 bg-back-secondary/45 p-6">
            <SessionRiskTimeline
              class="!mt-0 !border-0 !bg-transparent !p-0"
              :segments="entry.segments"
              :selected-chunk-id="selectedChunkBySession[entry.session_id] ?? null"
              @select-chunk="(k) => toggleChunk(entry.session_id, k)"
            />
          </section>

          <section class="rounded-3xl border border-white/15 bg-back-secondary/45 p-6">
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">
              {{ t('verify.chunkLogTitle', { count: entry.segments.length }) }}
            </p>

            <div class="mt-3 overflow-x-auto rounded-xl border border-white/15 bg-back-prime/75">
              <table class="w-full min-w-[520px] text-left text-xs">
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
                    v-for="seg in entry.segments"
                    :key="seg.id ?? seg.offset"
                    :class="[
                      'border-b border-white/10 transition last:border-b-0 hover:bg-white/[0.05]',
                      selectedChunkBySession[entry.session_id] === (seg.id ?? seg.offset) ? 'bg-white/[0.1]' : '',
                    ]"
                    @click="toggleChunk(entry.session_id, seg.id ?? seg.offset)"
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
          </section>
        </div>

        <footer class="rounded-2xl border border-white/15 bg-back-prime/85 px-5 py-4 text-xs text-slate-200">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="font-bold text-white">{{ t('verify.shaTitle') }}</span>
            <button
              type="button"
              class="cursor-pointer rounded-lg border border-white/25 bg-white/[0.06] px-2.5 py-1 text-[11px] font-bold text-white transition hover:bg-white/15 print:hidden"
              @click="copyDigest"
            >
              {{ copiedHash ? t('verify.copied') : t('verify.copyDigest') }}
            </button>
          </div>
          <p class="mt-1.5 break-all font-mono text-[11px] text-slate-100">{{ report.integrity_hash }}</p>
          <p class="mt-2 text-xs text-slate-200">
            {{ t('verify.shaDisclaimer') }}
          </p>
        </footer>
      </template>
    </div>
  </div>
</template>
