<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { authFetch } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { summarizeHistory } from '@/assets/js/historyStats'
import { useAudioCapture } from '@/assets/js/useAudioCapture'
import { useSpikeAlert } from '@/assets/js/useSpikeAlert'
import PlayButton from '@/components/ui/buttons/PlayButton.vue'
import CaptureControls from '@/components/dashboard/CaptureControls.vue'
import VolumeMeter from '@/components/dashboard/VolumeMeter.vue'
import VerdictDisplay from '@/components/dashboard/VerdictDisplay.vue'
import LiveLog from '@/components/dashboard/LiveLog.vue'
import StatsRow from '@/components/dashboard/StatsRow.vue'
import ActivityChart from '@/components/dashboard/ActivityChart.vue'
import LiveHistoryTable from '@/components/dashboard/LiveHistoryTable.vue'
import AudioProbeModal from '@/components/ui/modals/AudioProbeModal.vue'
import DashboardTutorial from '@/components/dashboard/DashboardTutorial.vue'
import RecordedAudioUploader from '@/components/dashboard/RecordedAudioUploader.vue'
import Icon from '@/components/ui/icons/Icon.vue'

const props = defineProps({
  user: { type: Object, required: true },
  updateQuota: { type: Function, required: true },
})

const route = useRoute()
const router = useRouter()
const { t } = useI18n()

const {
  isListening,
  isAnalyzingChunk,
  activeRecordingChunk,
  chunkElapsedSec,
  chunkProgressPct,
  lastChunkBytes,
  currentResult,
  liveLogs,
  history: liveHistory,
  devices,
  verifiedDevices,
  markVerifiedDevices,
  selectedDevice,
  mode,
  chunkSize,
  volume,
  statusText,
  statusWarn,
  errorMessage,
  fairUsageExceeded,
  refreshDevices,
  startCapture,
  stopCapture,
} = useAudioCapture({
  onQuota: props.updateQuota,
  onSessionExpired: () => router.replace('/login'),
})

const {
  isSupported: alertsSupported,
  alertsEnabled,
  alertNotice,
  toggleAlerts,
  recordVerdict,
  resetStreak,
} = useSpikeAlert()

const probeOpen = ref(false)
const isUploadAnalyzing = ref(false)
const inputSourceTab = ref(
  (() => {
    try {
      const saved = localStorage.getItem('fs_pref_input_source_tab')
      return saved === 'recorded' ? 'recorded' : 'live'
    } catch {
      return 'live'
    }
  })(),
) // 'live' | 'recorded'
const uploadVerdict = ref(null)
const showTerminal = ref(
  (() => {
    try {
      return localStorage.getItem('fs_pref_show_terminal') === 'true'
    } catch {
      return false
    }
  })(),
)

const toggleTerminal = () => {
  showTerminal.value = !showTerminal.value
  try {
    localStorage.setItem('fs_pref_show_terminal', String(showTerminal.value))
  } catch {}
}

const onAudioDetected = ({ bestDeviceId, activeDeviceIds }) => {
  markVerifiedDevices(activeDeviceIds)
  if (bestDeviceId) {
    mode.value = 'monitor'
    selectedDevice.value = bestDeviceId
  }
}

const displayedResult = computed(() =>
  inputSourceTab.value === 'recorded' && uploadVerdict.value ? uploadVerdict.value : currentResult.value,
)

const switchInputTab = (tab) => {
  if (isListening.value) return
  inputSourceTab.value = tab
  try {
    localStorage.setItem('fs_pref_input_source_tab', tab)
  } catch {}
}

const onUploadLog = (text) => {
  liveLogs.value.push({ id: Date.now() + Math.random(), time: new Date().toLocaleTimeString(), text, tone: 'muted' })
}

const onUploadChunkResult = (c) => {
  if (c?.quota_used != null) props.updateQuota(c.quota_used, c.quota_limit)
  const fake = Number(c.fake_prob) || 0
  const real = Number(c.real_prob) || Math.max(0, 1 - fake)
  const label = fake >= 0.7 ? 'FAKE' : real >= 0.7 ? 'REAL' : 'UNCERTAIN'
  const tone = label === 'FAKE' ? 'fake' : label === 'REAL' ? 'real' : 'uncertain'

  uploadVerdict.value = {
    label,
    tone,
    fake,
    real,
    silent: false,
    size: Math.round((c.duration_s || 0) * 32000),
    segmentIndex: c.chunk_index,
  }
  liveLogs.value.push({
    id: Date.now() + Math.random(),
    time: new Date().toLocaleTimeString(),
    text: `[${c.label || 'Upload'}] chunk #${c.chunk_index} (${c.start_s}s-${c.end_s}s): ${label} (fake=${fake.toFixed(3)}, session=${c.session_id})`,
    tone: tone === 'uncertain' ? 'warn' : tone,
  })
  liveHistory.value.unshift({
    id: `up-${c.session_id}-${c.chunk_index}-${Date.now()}`,
    time: `${c.start_s}s-${c.end_s}s`,
    chunk: c.chunk_index,
    size: Math.round((c.duration_s || 0) * 32000),
    label,
    tone,
    fake,
  })
}

const onUploadSessionComplete = () => {
  loadSavedHistory()
}

// Saved sessions from GET /api/history feed the stats row and the weekly chart.
const savedHistory = ref([])

const loadSavedHistory = async () => {
  try {
    const response = await authFetch('/api/history')
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`)
    const data = await response.json()
    savedHistory.value = Array.isArray(data) ? data : []
  } catch {
    savedHistory.value = []
  }
}

const summary = computed(() => summarizeHistory(savedHistory.value))
const toggle = () => (isListening.value ? stopCapture() : startCapture())
const buttonText = computed(() =>
  isListening.value ? t('dashboard.stopRecording') : t('dashboard.startRecording'),
)

watch(isListening, (now, before) => {
  if (!now) resetStreak()
  if (before && !now) loadSavedHistory()
})

watch(currentResult, (res) => {
  if (isListening.value && res) recordVerdict(res)
})

onMounted(() => {
  loadSavedHistory()
  if (route.query.autostart === '1') {
    router.replace({ path: '/dashboard', query: {} })
    startCapture()
  }
})
</script>

<template>
  <div class="flex flex-col gap-5">
    <!-- UC-12: Fair Usage Policy (FUP) alert banner for Lifetime users -->
    <div
      v-if="fairUsageExceeded"
      class="flex flex-col gap-1 rounded-2xl border-2 border-red-500/60 bg-red-500/15 px-5 py-4 text-red-200 shadow-lg"
      role="alert"
    >
      <p class="text-sm font-bold uppercase tracking-wider text-red-300">
        {{ t('dashboard.fupTitle') }}
      </p>
      <p class="text-sm text-red-100">
        {{ errorMessage || t('dashboard.fupBody') }}
      </p>
    </div>

    <p
      v-else-if="errorMessage"
      class="rounded-xl border border-red-400/40 bg-red-400/10 px-4 py-3 text-sm font-medium text-red-200"
      role="alert"
    >
      {{ errorMessage }}
    </p>

    <!-- Top row: controls on the left, result and developer log on the right -->
    <div class="grid gap-5 xl:grid-cols-12">
      <section
        class="flex min-w-0 flex-col gap-5 rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 p-6 shadow-[0_14px_34px_rgba(0,0,0,0.25)] xl:col-span-5"
      >
        <!-- Top-left Live / Recorded mode switch with sliding indicator icons -->
        <div class="flex items-center justify-between gap-2">
          <div data-tour="source-toggle" class="inline-flex rounded-xl border border-white/20 bg-back-prime/85 p-1 text-xs">
            <button
              type="button"
              :disabled="isListening"
              :class="[
                'inline-flex cursor-pointer items-center overflow-hidden rounded-lg px-3 py-1.5 font-semibold transition-all duration-200 disabled:opacity-45',
                inputSourceTab === 'live'
                  ? 'bg-white/15 text-white shadow-inner'
                  : 'text-slate-300 hover:bg-white/[0.06] hover:text-white',
              ]"
              @click="switchInputTab('live')"
            >
              <span
                :class="[
                  'inline-flex items-center overflow-hidden transition-all duration-300 ease-out',
                  inputSourceTab === 'live' ? 'mr-1.5 max-w-4 translate-x-0 opacity-100' : 'mr-0 max-w-0 -translate-x-2 opacity-0',
                ]"
                aria-hidden="true"
              >
                <span class="size-2 rounded-full bg-danger shadow-[0_0_8px_rgba(255,150,161,0.9)]" />
              </span>
              <span>{{ t('dashboard.liveTab') }}</span>
            </button>

            <button
              type="button"
              :disabled="isListening"
              :class="[
                'inline-flex cursor-pointer items-center overflow-hidden rounded-lg px-3 py-1.5 font-semibold transition-all duration-200 disabled:opacity-45',
                inputSourceTab === 'recorded'
                  ? 'bg-white/15 text-white shadow-inner'
                  : 'text-slate-300 hover:bg-white/[0.06] hover:text-white',
              ]"
              @click="switchInputTab('recorded')"
            >
              <span
                :class="[
                  'inline-flex items-center overflow-hidden transition-all duration-300 ease-out',
                  inputSourceTab === 'recorded' ? 'mr-1.5 max-w-4 translate-x-0 opacity-100' : 'mr-0 max-w-0 -translate-x-2 opacity-0',
                ]"
                aria-hidden="true"
              >
                <Icon name="play" :size="11" class="text-brand-green" />
              </span>
              <span>{{ t('dashboard.recordedTab') }}</span>
            </button>
          </div>
          <span class="text-xs font-medium text-slate-200">
            {{ inputSourceTab === 'live' ? t('dashboard.liveHint') : t('dashboard.recordedHint') }}
          </span>
        </div>

        <template v-if="inputSourceTab === 'live'">
          <div data-tour="play-control" class="flex items-center gap-5">
            <PlayButton size="sm" :playing="isListening" :pulse="isListening" :label="buttonText" @click="toggle" />
            <div class="min-w-0 flex-1">
              <div class="flex items-center justify-between gap-2">
                <p class="text-sm font-bold text-white">{{ buttonText }}</p>
                <button
                  data-tour="auto-detect"
                  type="button"
                  :disabled="isListening"
                  class="cursor-pointer rounded-lg border border-brand-green/60 bg-[#2f6b5e] px-3 py-1 text-xs font-bold text-white shadow-xs transition-all duration-200 hover:-translate-y-0.5 hover:border-brand-green hover:bg-[#387d6e] hover:shadow-[0_6px_16px_rgba(47,107,94,0.45)] disabled:pointer-events-none disabled:opacity-40"
                  @click="probeOpen = true"
                >
                  {{ t('dashboard.autoDetect') }}
                </button>
              </div>
              <VolumeMeter :volume="volume" class="mt-3" />
            </div>
          </div>

          <div data-tour="capture-controls">
            <CaptureControls
              v-model:mode="mode"
              v-model:selected-device="selectedDevice"
              v-model:chunk-size="chunkSize"
              :devices="devices"
              :verified-devices="verifiedDevices"
              :locked="isListening"
            />
          </div>
        </template>

        <RecordedAudioUploader
          v-else
          v-model:chunk-size="chunkSize"
          :disabled="isListening"
          @analyzing-change="isUploadAnalyzing = $event"
          @chunk-result="onUploadChunkResult"
          @session-complete="onUploadSessionComplete"
          @log="onUploadLog"
          @error="(msg) => { if (msg) errorMessage = msg }"
        />

        <AudioProbeModal
          v-model="probeOpen"
          :devices="devices"
          :refresh-devices="refreshDevices"
          @detected="onAudioDetected"
          @switch-tab-mode="mode = 'tab'"
        />
      </section>

      <div class="flex flex-col xl:col-span-7">
        <section
          data-tour="verdict-panel"
          class="relative flex flex-1 flex-col justify-center rounded-3xl border border-white/15 bg-gradient-to-br from-back-secondary via-[#293246] to-back-prime px-6 pb-8 pt-14 shadow-[0_14px_34px_rgba(0,0,0,0.28)] transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] sm:pt-12"
        >
          <div class="absolute right-4 top-4 flex flex-wrap items-center justify-end gap-2">
            <button
              v-if="alertsSupported"
              data-tour="alerts-toggle"
              type="button"
              :title="alertsEnabled ? t('dashboard.alertsOnTitle') : t('dashboard.alertsOffTitle')"
              :class="[
                'inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-all duration-200 hover:-translate-y-0.5',
                alertsEnabled
                  ? 'border-brand-green/65 bg-brand-green/20 text-white hover:bg-brand-green/30'
                  : 'border-white/25 bg-back-prime/80 text-slate-200 hover:border-brand-green/55 hover:text-white',
              ]"
              @click="toggleAlerts"
            >
              <span :class="['size-1.5 rounded-full', alertsEnabled ? 'bg-brand-green' : 'bg-slate-400']" />
              <span>{{ alertsEnabled ? t('dashboard.alertsOn') : t('dashboard.alertsOff') }}</span>
            </button>

            <button
              data-tour="terminal-toggle"
              type="button"
              class="cursor-pointer rounded-lg border border-white/25 bg-back-prime/80 px-2.5 py-1 font-mono text-xs font-semibold text-slate-200 transition-all duration-200 hover:-translate-y-0.5 hover:border-brand-green/65 hover:bg-brand-green/15 hover:text-secondary"
              @click="toggleTerminal"
            >
              {{ showTerminal ? t('dashboard.hideTerminal') : t('dashboard.showTerminal') }}
            </button>
          </div>

          <p v-if="alertNotice" class="mb-2 text-center text-xs font-medium text-amber-200" role="status">
            {{ alertNotice }}
          </p>

          <VerdictDisplay
            :result="displayedResult"
            :listening="isListening"
            :analyzing="isAnalyzingChunk || isUploadAnalyzing"
            :active-chunk="activeRecordingChunk"
            :chunk-elapsed="chunkElapsedSec"
            :chunk-total="chunkSize"
            :chunk-progress="chunkProgressPct"
            :last-chunk-bytes="lastChunkBytes"
            :status-text="statusText"
            :status-warn="statusWarn"
          />
        </section>

        <!-- Smooth grid-row expansion + CRT TV scanline transition -->
        <div
          :class="[
            'grid transition-[grid-template-rows,margin-top,opacity] duration-500 ease-[cubic-bezier(0.22,1,0.36,1)]',
            showTerminal ? 'mt-5 grid-rows-[1fr] opacity-100' : 'pointer-events-none mt-0 grid-rows-[0fr] opacity-0',
          ]"
        >
          <div class="overflow-hidden">
            <div :class="showTerminal ? 'crt-screen-on' : 'crt-screen-off'">
              <LiveLog :logs="liveLogs" :listening="isListening" />
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Middle row -->
    <div data-tour="stats-row">
      <StatsRow
        :used-seconds="user.quota_used"
        :limit-seconds="user.quota_limit"
        :total="summary.total"
        :ai="summary.ai"
        :human="summary.human"
      />
    </div>

    <!-- Bottom row -->
    <div class="grid gap-5 xl:grid-cols-3">
      <ActivityChart class="min-w-0 xl:col-span-1" :history="savedHistory" />
      <LiveHistoryTable class="min-w-0 xl:col-span-2" :rows="liveHistory" />
    </div>

    <DashboardTutorial />
  </div>
</template>
