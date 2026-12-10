<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from '@/assets/js/i18n'
import { useAudioCapture } from '@/assets/js/useAudioCapture'
import PlayButton from '@/components/ui/buttons/PlayButton.vue'
import CaptureControls from '@/components/dashboard/CaptureControls.vue'
import VolumeMeter from '@/components/dashboard/VolumeMeter.vue'
import VerdictDisplay from '@/components/dashboard/VerdictDisplay.vue'
import AudioProbeModal from '@/components/ui/modals/AudioProbeModal.vue'
import DashboardTutorial from '@/components/dashboard/DashboardTutorial.vue'

// Scenario A: free users get the controls, the record button, live AI status, and the verdict.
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
  refreshDevices,
  startCapture,
  stopCapture,
} = useAudioCapture({
  onQuota: props.updateQuota,
  onSessionExpired: () => router.replace('/login'),
})

const probeOpen = ref(false)
const onAudioDetected = ({ bestDeviceId, activeDeviceIds }) => {
  markVerifiedDevices(activeDeviceIds)
  if (bestDeviceId) {
    mode.value = 'monitor'
    selectedDevice.value = bestDeviceId
  }
}

const toggle = () => (isListening.value ? stopCapture() : startCapture())
const buttonLabel = computed(() =>
  isListening.value ? t('dashboard.stopRecording') : t('dashboard.startRecording'),
)

onMounted(() => {
  if (route.query.autostart === '1') {
    router.replace({ path: '/dashboard', query: {} })
    startCapture()
  }
})
</script>

<template>
  <div class="mx-auto flex max-w-[620px] flex-col items-center gap-8 py-6">
    <div data-tour="play-control" class="flex flex-col items-center gap-4">
      <PlayButton
        size="xl"
        :playing="isListening"
        :pulse="isListening"
        :label="buttonLabel"
        @click="toggle"
      />
      <p class="text-sm font-bold text-slate-100">{{ buttonLabel }}</p>
      <div class="w-56">
        <VolumeMeter :volume="volume" />
      </div>
    </div>

    <div
      data-tour="verdict-panel"
      class="w-full rounded-3xl border border-white/15 bg-gradient-to-br from-back-secondary/65 to-back-prime px-6 py-7 shadow-[0_14px_34px_rgba(0,0,0,0.25)]"
    >
      <VerdictDisplay
        :result="currentResult"
        :listening="isListening"
        :analyzing="isAnalyzingChunk"
        :active-chunk="activeRecordingChunk"
        :chunk-elapsed="chunkElapsedSec"
        :chunk-total="chunkSize"
        :chunk-progress="chunkProgressPct"
        :last-chunk-bytes="lastChunkBytes"
        :status-text="statusText"
        :status-warn="statusWarn"
        size="xl"
      />
    </div>

    <p
      v-if="errorMessage"
      class="max-w-[440px] rounded-xl border border-red-400/40 bg-red-400/10 px-4 py-3 text-center text-sm font-medium text-red-200"
      role="alert"
    >
      {{ errorMessage }}
    </p>

    <section
      class="w-full rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 p-6 shadow-[0_12px_30px_rgba(0,0,0,0.22)]"
    >
      <div class="mb-4 flex items-center justify-between gap-2">
        <span class="text-xs font-bold uppercase tracking-wider text-slate-200">
          {{ t('dashboard.audioSetup') }}
        </span>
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
    </section>

    <AudioProbeModal
      v-model="probeOpen"
      :devices="devices"
      :refresh-devices="refreshDevices"
      @detected="onAudioDetected"
      @switch-tab-mode="mode = 'tab'"
    />

    <DashboardTutorial />
  </div>
</template>
