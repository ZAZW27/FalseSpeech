<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { authFetch, clearToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { formatDateTime } from '@/assets/js/format'
import AppLayout from '@/components/layout/AppLayout.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import PageSkeleton from '@/components/ui/skeletons/PageSkeleton.vue'
import Icon from '@/components/ui/icons/Icon.vue'
import HistorySessionItem from '@/components/history/HistorySessionItem.vue'
import ExportPreviewModal from '@/components/history/ExportPreviewModal.vue'

const PAGE_SIZE = 10

const router = useRouter()
const { t } = useI18n()

const verdictOptions = computed(() => [
  { value: 'all', label: t('history.verdictOptions.all') },
  { value: 'real', label: t('history.verdictOptions.real') },
  { value: 'fake', label: t('history.verdictOptions.fake') },
  { value: 'mixed', label: t('history.verdictOptions.mixed') },
  { value: 'has_fake', label: t('history.verdictOptions.has_fake') },
])

const sourceOptions = computed(() => [
  { value: 'all', label: t('history.sourceOptions.all') },
  { value: 'web', label: t('history.sourceOptions.web') },
  { value: 'upload', label: t('history.sourceOptions.upload') },
  { value: 'android', label: t('history.sourceOptions.android') },
])

const sortOptions = computed(() => [
  { value: 'newest', label: t('history.sortOptions.newest') },
  { value: 'oldest', label: t('history.sortOptions.oldest') },
  { value: 'highest_risk', label: t('history.sortOptions.highest_risk') },
  { value: 'most_chunks', label: t('history.sortOptions.most_chunks') },
])

const history = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const toastMessage = ref('')

// Filters
const search = ref('')
const verdictFilter = ref('all')
const sourceFilter = ref('all')
const sortBy = ref('newest')
const startDate = ref('')
const endDate = ref('')
const activePreset = ref('all')
const page = ref(1)

// Expanded sessions & cached chunks per session_id
const expandedIds = reactive(new Set())
const selectedIds = reactive(new Set())
const segmentsBySession = reactive({})
const loadingSegmentsBySession = reactive({})

// Export Preview Modal state
const exportModalOpen = ref(false)
const exportSessionId = ref(null)
const exportSessionIds = ref(null)
const exportSessionTitle = ref('')
const batchSharing = ref(false)
const batchShareUrl = ref('')

const showToast = (msg) => {
  toastMessage.value = msg
  setTimeout(() => {
    if (toastMessage.value === msg) toastMessage.value = ''
  }, 3000)
}

const openExportModal = ({ sessionId = null, sessionIds = null, title = '' } = {}) => {
  exportSessionId.value = sessionId
  exportSessionIds.value = sessionIds
  exportSessionTitle.value = title
  exportModalOpen.value = true
}

const toggleSelectSession = (sessionId) => {
  if (selectedIds.has(sessionId)) selectedIds.delete(sessionId)
  else selectedIds.add(sessionId)
  batchShareUrl.value = ''
}

const clearSelection = () => {
  selectedIds.clear()
  batchShareUrl.value = ''
}

const exportSelectedSessions = () => {
  if (!selectedIds.size) return
  openExportModal({ sessionIds: [...selectedIds] })
}

const shareSelectedSessions = async () => {
  if (!selectedIds.size || batchSharing.value) return
  batchSharing.value = true
  try {
    const res = await authFetch('/api/history/share-batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_ids: [...selectedIds] }),
    })
    if (!res.ok) throw new Error('Batch share failed')
    const data = await res.json()
    const fullUrl = `${window.location.origin}${data.share_path}`
    batchShareUrl.value = fullUrl
    try {
      await navigator.clipboard.writeText(fullUrl)
      showToast(t('history.toastBatchCopied', { count: data.count }))
    } catch {
      showToast(t('history.toastBatchCreated', { count: data.count }))
    }
  } catch {
    showToast(t('history.toastBatchErr'))
  } finally {
    batchSharing.value = false
  }
}

const activeExportFilters = computed(() => ({
  verdict: verdictFilter.value,
  source: sourceFilter.value,
  search: search.value.trim(),
  startDate: startDate.value,
  endDate: endDate.value,
}))

const loadHistory = async () => {
  isLoading.value = true
  errorMessage.value = ''

  try {
    const response = await authFetch('/api/history?limit=300')

    if (response.status === 401) {
      clearToken()
      router.replace('/login')
      return
    }
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`)

    const data = await response.json()
    history.value = Array.isArray(data) ? data : []
  } catch {
    errorMessage.value = t('history.loadError')
  } finally {
    isLoading.value = false
  }
}

const loadSessionSegments = async (sessionId) => {
  if (segmentsBySession[sessionId] || loadingSegmentsBySession[sessionId]) return
  loadingSegmentsBySession[sessionId] = true
  try {
    const res = await authFetch(`/api/history/${encodeURIComponent(sessionId)}`)
    if (res.status === 401) {
      clearToken()
      router.replace('/login')
      return
    }
    if (!res.ok) throw new Error('Failed to load session chunks')
    const detail = await res.json()
    segmentsBySession[sessionId] = Array.isArray(detail.segments) ? detail.segments : []
  } catch {
    segmentsBySession[sessionId] = []
  } finally {
    loadingSegmentsBySession[sessionId] = false
  }
}

const toggleSession = (sessionId) => {
  if (expandedIds.has(sessionId)) {
    expandedIds.delete(sessionId)
  } else {
    expandedIds.add(sessionId)
    loadSessionSegments(sessionId)
  }
}

const toLocalDatetimeInput = (date) => {
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

const applyDatePreset = (preset) => {
  activePreset.value = preset
  if (preset === 'all') {
    startDate.value = ''
    endDate.value = ''
    return
  }
  const now = new Date()
  const from = new Date(now)
  if (preset === 'today') {
    from.setHours(0, 0, 0, 0)
  } else if (preset === '7d') {
    from.setDate(now.getDate() - 7)
  } else if (preset === '30d') {
    from.setDate(now.getDate() - 30)
  }
  startDate.value = toLocalDatetimeInput(from)
  endDate.value = toLocalDatetimeInput(now)
}

const clearFilters = () => {
  search.value = ''
  verdictFilter.value = 'all'
  sourceFilter.value = 'all'
  sortBy.value = 'newest'
  startDate.value = ''
  endDate.value = ''
  activePreset.value = 'all'
}

const hasActiveFilters = computed(
  () =>
    Boolean(search.value.trim()) ||
    verdictFilter.value !== 'all' ||
    sourceFilter.value !== 'all' ||
    Boolean(startDate.value) ||
    Boolean(endDate.value),
)

const filteredSessions = computed(() => {
  const query = search.value.trim().toLowerCase().replace(/^#/, '')
  const fromMs = startDate.value ? new Date(startDate.value).getTime() : null
  const toMs = endDate.value ? new Date(endDate.value).getTime() : null

  const filtered = history.value.filter((item) => {
    if (verdictFilter.value === 'has_fake') {
      if ((item.fake_count || 0) <= 0 && item.verdict !== 'fake' && item.verdict !== 'mixed') return false
    } else if (verdictFilter.value !== 'all' && item.verdict !== verdictFilter.value) {
      return false
    }

    const src = String(item.source || 'web').toLowerCase()
    if (sourceFilter.value !== 'all' && src !== sourceFilter.value) return false

    const itemMs = new Date(item.started_at).getTime()
    if (fromMs !== null && !Number.isNaN(fromMs) && itemMs < fromMs) return false
    if (toMs !== null && !Number.isNaN(toMs) && itemMs > toMs) return false

    if (query) {
      const formattedDate = formatDateTime(item.started_at).toLowerCase()
      const haystack = [
        item.session_id,
        item.title || '',
        item.notes || '',
        item.verdict || '',
        src,
        String(item.started_at || ''),
        formattedDate,
      ]
        .join(' ')
        .toLowerCase()
      if (!haystack.includes(query)) return false
    }

    return true
  })

  return filtered.sort((a, b) => {
    if (sortBy.value === 'oldest') return new Date(a.started_at) - new Date(b.started_at)
    if (sortBy.value === 'highest_risk') return (b.fake_ratio || 0) - (a.fake_ratio || 0)
    if (sortBy.value === 'most_chunks') return (b.total_chunks || 0) - (a.total_chunks || 0)
    return new Date(b.started_at) - new Date(a.started_at)
  })
})

const kpiSummary = computed(() => {
  const list = filteredSessions.value
  const totalSessions = list.length
  const totalChunks = list.reduce((acc, s) => acc + (Number(s.total_chunks) || 0), 0)
  const fakeChunks = list.reduce((acc, s) => acc + (Number(s.fake_count) || 0), 0)
  const aiSessions = list.filter((s) => (s.fake_count || 0) > 0 || s.verdict === 'fake' || s.verdict === 'mixed').length
  const humanSessions = totalSessions - aiSessions
  const avgRisk = totalSessions
    ? Math.round((list.reduce((acc, s) => acc + (Number(s.fake_ratio) || 0), 0) / totalSessions) * 100)
    : 0
  return { totalSessions, totalChunks, fakeChunks, aiSessions, humanSessions, avgRisk }
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredSessions.value.length / PAGE_SIZE)))
const pageSessions = computed(() =>
  filteredSessions.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE),
)

const allPageExpanded = computed(
  () => pageSessions.value.length > 0 && pageSessions.value.every((s) => expandedIds.has(s.session_id)),
)

const allPageSelected = computed(
  () => pageSessions.value.length > 0 && pageSessions.value.every((s) => selectedIds.has(s.session_id)),
)

const toggleSelectAllOnPage = () => {
  if (allPageSelected.value) {
    pageSessions.value.forEach((s) => selectedIds.delete(s.session_id))
  } else {
    pageSessions.value.forEach((s) => selectedIds.add(s.session_id))
  }
  batchShareUrl.value = ''
}

const toggleExpandAllOnPage = () => {
  if (allPageExpanded.value) {
    pageSessions.value.forEach((s) => expandedIds.delete(s.session_id))
  } else {
    pageSessions.value.forEach((s) => {
      expandedIds.add(s.session_id)
      loadSessionSegments(s.session_id)
    })
  }
}

const rangeLabel = computed(() => {
  const total = filteredSessions.value.length
  if (!total) return t('history.noSessions')
  const from = (page.value - 1) * PAGE_SIZE + 1
  const to = Math.min(total, page.value * PAGE_SIZE)
  return t('history.showingRange', { from, to, total })
})

const goPrevious = () => {
  if (page.value > 1) page.value -= 1
}
const goNext = () => {
  if (page.value < totalPages.value) page.value += 1
}

const handleSaveMeta = async ({ sessionId, title, notes }) => {
  try {
    const res = await authFetch(`/api/history/${encodeURIComponent(sessionId)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, notes }),
    })
    if (!res.ok) throw new Error('Update failed')
    const updated = await res.json()
    const idx = history.value.findIndex((s) => s.session_id === sessionId)
    if (idx !== -1) history.value[idx] = { ...history.value[idx], ...updated }
    showToast(t('history.toastSaved'))
  } catch {
    showToast(t('history.toastSaveErr'))
  }
}

const handleDeleteSession = async (sessionId) => {
  try {
    const res = await authFetch(`/api/history/${encodeURIComponent(sessionId)}`, { method: 'DELETE' })
    if (!res.ok && res.status !== 204) throw new Error('Delete failed')
    history.value = history.value.filter((s) => s.session_id !== sessionId)
    expandedIds.delete(sessionId)
    selectedIds.delete(sessionId)
    delete segmentsBySession[sessionId]
    showToast(t('history.toastDeleted', { id: sessionId }))
  } catch {
    showToast(t('history.toastDeleteErr'))
  }
}

watch([search, verdictFilter, sourceFilter, startDate, endDate, sortBy], () => {
  page.value = 1
})

onMounted(loadHistory)
</script>

<template>
  <AppLayout :title="t('history.title')" :subtitle="t('history.subtitle')">
    <div class="flex flex-col gap-5">
      <div
        v-if="toastMessage"
        class="rounded-xl border border-brand-green/45 bg-brand-green/15 px-4 py-2.5 text-xs font-bold text-secondary"
        role="status"
      >
        {{ toastMessage }}
      </div>

      <div
        v-if="errorMessage"
        class="rounded-3xl border border-red-400/40 bg-red-400/10 p-8 text-center"
        role="alert"
      >
        <p class="text-red-200">{{ errorMessage }}</p>
        <BaseButton class="mt-5" @click="loadHistory">{{ t('common.tryAgain') }}</BaseButton>
      </div>

      <PageSkeleton v-else-if="isLoading" variant="history" :show-header="false" />

      <div
        v-else-if="!history.length"
        class="flex flex-col items-center rounded-3xl border border-white/15 bg-back-secondary/45 px-6 py-16 text-center"
      >
        <p class="max-w-[360px] text-slate-200">{{ t('history.empty') }}</p>
        <BaseButton to="/dashboard" class="mt-6">{{ t('history.startRecording') }}</BaseButton>
      </div>

      <template v-else>
        <!-- HR KPI Overview Strip -->
        <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <div class="rounded-2xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 px-5 py-4">
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">{{ t('history.kpi.sessionsShown') }}</p>
            <p class="mt-1.5 text-2xl font-extrabold tabular-nums text-white">{{ kpiSummary.totalSessions }}</p>
            <p class="mt-0.5 text-xs font-medium text-slate-200">
              {{ t('history.kpi.analyzedChunks', { count: kpiSummary.totalChunks }) }}
            </p>
          </div>

          <div class="rounded-2xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 px-5 py-4">
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">{{ t('history.kpi.aiFlaggedSessions') }}</p>
            <p class="mt-1.5 text-2xl font-extrabold tabular-nums text-danger">{{ kpiSummary.aiSessions }}</p>
            <p class="mt-0.5 text-xs font-medium text-slate-200">
              {{ t('history.kpi.suspiciousChunks', { count: kpiSummary.fakeChunks }) }}
            </p>
          </div>

          <div class="rounded-2xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 px-5 py-4">
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">{{ t('history.kpi.humanVerified') }}</p>
            <p class="mt-1.5 text-2xl font-extrabold tabular-nums text-brand-green">{{ kpiSummary.humanSessions }}</p>
            <p class="mt-0.5 text-xs font-medium text-slate-200">{{ t('history.kpi.cleanSessions') }}</p>
          </div>

          <div class="rounded-2xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 px-5 py-4">
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-200">{{ t('history.kpi.avgAiRisk') }}</p>
            <p class="mt-1.5 text-2xl font-extrabold tabular-nums text-white">{{ kpiSummary.avgRisk }}%</p>
            <p class="mt-0.5 text-xs font-medium text-slate-200">{{ t('history.kpi.acrossFiltered') }}</p>
          </div>
        </div>

        <!-- Search, Time-Range Filters & Export Modal Trigger -->
        <section class="flex flex-col gap-4 rounded-3xl border border-white/15 bg-back-secondary/45 p-5">
          <div class="grid gap-3 md:grid-cols-12">
            <div class="relative md:col-span-5">
              <label for="history-search" class="sr-only">{{ t('history.searchPlaceholder') }}</label>
              <span class="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-300">
                <Icon name="search" :size="17" />
              </span>
              <input
                id="history-search"
                v-model="search"
                type="search"
                :placeholder="t('history.searchPlaceholder')"
                class="h-11 w-full rounded-xl border border-white/20 bg-white/[0.06] pl-10 pr-4 text-sm text-white placeholder:text-slate-400 focus:border-brand-green focus:outline-none"
              />
            </div>

            <div class="md:col-span-3">
              <select
                id="history-verdict"
                v-model="verdictFilter"
                class="h-11 w-full rounded-xl border border-white/20 bg-back-prime px-3.5 text-sm font-medium text-white transition hover:border-brand-green/50 focus:border-brand-green focus:outline-none"
              >
                <option v-for="option in verdictOptions" :key="option.value" :value="option.value">
                  {{ option.label }}
                </option>
              </select>
            </div>

            <div class="md:col-span-2">
              <select
                id="history-source"
                v-model="sourceFilter"
                class="h-11 w-full rounded-xl border border-white/20 bg-back-prime px-3.5 text-sm font-medium text-white transition hover:border-brand-green/50 focus:border-brand-green focus:outline-none"
              >
                <option v-for="option in sourceOptions" :key="option.value" :value="option.value">
                  {{ option.label }}
                </option>
              </select>
            </div>

            <div class="md:col-span-2">
              <select
                id="history-sort"
                v-model="sortBy"
                class="h-11 w-full rounded-xl border border-white/20 bg-back-prime px-3.5 text-sm font-medium text-white transition hover:border-brand-green/50 focus:border-brand-green focus:outline-none"
              >
                <option v-for="option in sortOptions" :key="option.value" :value="option.value">
                  {{ option.label }}
                </option>
              </select>
            </div>
          </div>

          <div class="flex flex-col gap-3 border-t border-white/15 pt-3.5 lg:flex-row lg:items-end lg:justify-between">
            <div class="flex flex-wrap items-end gap-3">
              <div>
                <label for="history-start" class="block text-[10px] font-bold uppercase tracking-wider text-slate-200">
                  {{ t('history.fromDateTime') }}
                </label>
                <input
                  id="history-start"
                  v-model="startDate"
                  type="datetime-local"
                  class="mt-1 h-10 rounded-xl border border-white/20 bg-back-prime px-3 text-xs text-white focus:border-brand-green focus:outline-none"
                  @input="activePreset = 'custom'"
                />
              </div>

              <div>
                <label for="history-end" class="block text-[10px] font-bold uppercase tracking-wider text-slate-200">
                  {{ t('history.toDateTime') }}
                </label>
                <input
                  id="history-end"
                  v-model="endDate"
                  type="datetime-local"
                  class="mt-1 h-10 rounded-xl border border-white/20 bg-back-prime px-3 text-xs text-white focus:border-brand-green focus:outline-none"
                  @input="activePreset = 'custom'"
                />
              </div>

              <div class="flex flex-wrap items-center gap-1.5">
                <button
                  v-for="preset in [
                    { id: 'all', label: t('history.presets.all') },
                    { id: 'today', label: t('history.presets.today') },
                    { id: '7d', label: t('history.presets.d7') },
                    { id: '30d', label: t('history.presets.d30') },
                  ]"
                  :key="preset.id"
                  type="button"
                  :class="[
                    'h-10 cursor-pointer rounded-xl border px-3 text-xs font-bold transition-all duration-200 hover:-translate-y-0.5',
                    activePreset === preset.id
                      ? 'border-brand-green bg-gradient-to-r from-[#E0F8C7] to-[#B7D894] text-back-prime shadow-xs'
                      : 'border-white/20 bg-white/[0.06] text-slate-200 hover:border-brand-green/55 hover:text-white',
                  ]"
                  @click="applyDatePreset(preset.id)"
                >
                  {{ preset.label }}
                </button>

                <button
                  v-if="hasActiveFilters"
                  type="button"
                  class="h-10 cursor-pointer rounded-xl border border-white/25 bg-white/[0.06] px-3 text-xs font-bold text-slate-200 transition hover:bg-white/15 hover:text-white"
                  @click="clearFilters"
                >
                  {{ t('common.reset') }}
                </button>
              </div>
            </div>

            <div class="flex items-center">
              <button
                type="button"
                :disabled="!filteredSessions.length"
                class="h-10 cursor-pointer rounded-xl bg-gradient-to-r from-[#E0F8C7] via-[#c5e5a2] to-[#B7D894] px-5 text-xs font-extrabold text-back-prime shadow-[0_6px_18px_rgba(183,216,148,0.28)] transition-all duration-200 hover:-translate-y-0.5 hover:brightness-108 hover:shadow-[0_10px_24px_rgba(183,216,148,0.45)] disabled:pointer-events-none disabled:opacity-40"
                @click="openExportModal()"
              >
                {{ t('history.exportReport') }}
              </button>
            </div>
          </div>
        </section>

        <!-- List Header + Bulk Actions -->
        <div v-if="filteredSessions.length" class="flex flex-wrap items-center justify-between gap-3 px-1">
          <div class="flex flex-wrap items-center gap-3">
            <label class="relative inline-flex cursor-pointer items-center gap-2 text-xs font-bold text-slate-100">
              <span class="relative flex items-center">
                <input
                  type="checkbox"
                  :checked="allPageSelected"
                  class="peer size-4 cursor-pointer appearance-none rounded border-2 border-white/40 bg-back-prime transition hover:border-brand-green checked:border-brand-green checked:bg-brand-green"
                  @change="toggleSelectAllOnPage"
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
              </span>
              <span>{{ t('history.selectAllPage') }}</span>
            </label>

            <template v-if="selectedIds.size > 0">
              <span class="rounded-full border border-brand-green/50 bg-brand-green/15 px-2.5 py-0.5 text-[11px] font-bold text-secondary">
                {{ t('history.selectedCount', { count: selectedIds.size }) }}
              </span>
              <button
                type="button"
                class="cursor-pointer rounded-lg bg-gradient-to-r from-[#E0F8C7] to-[#B7D894] px-3 py-1.5 text-xs font-extrabold text-back-prime shadow-xs transition hover:-translate-y-0.5 hover:brightness-108"
                @click="exportSelectedSessions"
              >
                {{ t('history.exportSelected') }}
              </button>
              <button
                type="button"
                :disabled="batchSharing"
                class="cursor-pointer rounded-lg border border-white/25 bg-white/10 px-3 py-1.5 text-xs font-bold text-white transition hover:-translate-y-0.5 hover:bg-white/20 disabled:opacity-45"
                @click="shareSelectedSessions"
              >
                {{ batchSharing ? t('history.signing') : t('history.shareSelected') }}
              </button>
              <a
                v-if="batchShareUrl"
                :href="batchShareUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="rounded-lg border border-white/25 bg-white/[0.06] px-2.5 py-1.5 text-xs font-bold text-white transition hover:bg-white/15"
              >
                {{ t('history.openLink') }}
              </a>
              <button
                type="button"
                class="cursor-pointer text-xs font-bold text-slate-200 transition hover:text-white"
                @click="clearSelection"
              >
                {{ t('common.clear') }}
              </button>
            </template>
            <p v-else class="hidden text-xs font-medium text-slate-200 sm:block">
              {{ t('history.selectHint') }}
            </p>
          </div>

          <button
            type="button"
            class="shrink-0 cursor-pointer rounded-lg border border-white/25 bg-white/[0.06] px-3 py-1.5 text-xs font-bold text-white transition hover:-translate-y-0.5 hover:border-brand-green/55 hover:bg-white/15"
            @click="toggleExpandAllOnPage"
          >
            {{ allPageExpanded ? t('history.collapseAll') : t('history.expandAll') }}
          </button>
        </div>

        <p
          v-if="!filteredSessions.length"
          class="rounded-3xl border border-white/15 bg-back-secondary/45 px-6 py-12 text-center text-sm text-slate-200"
        >
          {{ t('history.noMatch') }}
        </p>

        <div v-else class="flex flex-col gap-3">
          <HistorySessionItem
            v-for="session in pageSessions"
            :key="session.session_id"
            :session="session"
            :expanded="expandedIds.has(session.session_id)"
            :selected="selectedIds.has(session.session_id)"
            :segments="segmentsBySession[session.session_id] ?? null"
            :loading-segments="Boolean(loadingSegmentsBySession[session.session_id])"
            @toggle="toggleSession"
            @toggle-select="toggleSelectSession"
            @save-meta="handleSaveMeta"
            @delete="handleDeleteSession"
            @open-export="openExportModal"
          />
        </div>

        <!-- Pagination -->
        <div class="flex flex-col items-center justify-between gap-4 sm:flex-row">
          <p class="text-sm font-medium text-slate-200">{{ rangeLabel }}</p>
          <div class="flex items-center gap-3">
            <BaseButton variant="outlineLight" size="sm" :disabled="page <= 1" @click="goPrevious">
              {{ t('history.previous') }}
            </BaseButton>
            <span class="text-sm font-semibold text-slate-200">
              {{ t('history.pageOf', { page, total: totalPages }) }}
            </span>
            <BaseButton variant="outlineLight" size="sm" :disabled="page >= totalPages" @click="goNext">
              {{ t('history.next') }}
            </BaseButton>
          </div>
        </div>
      </template>
    </div>

    <ExportPreviewModal
      v-model="exportModalOpen"
      :session-id="exportSessionId"
      :session-ids="exportSessionIds"
      :session-title="exportSessionTitle"
      :filters="activeExportFilters"
      @downloaded="(file) => showToast(t('history.toastDownloaded', { file }))"
    />
  </AppLayout>
</template>
