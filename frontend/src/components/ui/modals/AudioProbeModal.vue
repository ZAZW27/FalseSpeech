<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from '@/assets/js/i18n'
import BaseModal from '@/components/ui/modals/BaseModal.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'

const { t } = useI18n()

const PROBE_AUDIO_URL = '/audio/probe-chime.wav'
const PROBE_MS = 1600
const ACTIVE_PEAK_THRESHOLD = 4

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  devices: { type: Array, default: () => [] },
  refreshDevices: { type: Function, required: true },
})

const emit = defineEmits(['update:modelValue', 'detected', 'switch-tab-mode'])

// Per-device scan results: { deviceId, label, kind: 'internal'|'external', status, peak }
const rows = ref([])
const isScanning = ref(false)
const scanDone = ref(false)
const selectedDriverId = ref('')
const isPlayingTone = ref(false)
let cancelScan = false
let playbackCtx = null
let captureCtx = null
let toneGain = null
let toneSource = null
let synthOscs = []
let cachedAudioBuffer = null
let fadeTimer = null
let activeHandles = []

const isInternalDriver = (label) => {
  const s = String(label || '').toLowerCase()
  if (/monitor|loopback|stereo mix|what u hear|blackhole|soundflower|virtual cable|vb-audio/i.test(s)) {
    return true
  }
  return false
}

const hasAnyInternalDriver = computed(() => rows.value.some((r) => r.kind === 'internal'))
const activeInternalRows = computed(() => rows.value.filter((r) => r.status === 'active' && r.kind === 'internal'))
const activeExternalRows = computed(() => rows.value.filter((r) => r.status === 'active' && r.kind === 'external'))
const noInternalDetected = computed(() => scanDone.value && activeInternalRows.value.length === 0)
const selectedRow = computed(() => rows.value.find((r) => r.deviceId === selectedDriverId.value) || null)

const getPlaybackContext = () => {
  const Context = window.AudioContext || window.webkitAudioContext
  if (!Context) return null
  if (!playbackCtx || playbackCtx.state === 'closed') {
    playbackCtx = new Context()
  }
  if (playbackCtx.state === 'suspended') {
    playbackCtx.resume().catch(() => {})
  }
  return playbackCtx
}

const getCaptureContext = () => {
  const Context = window.AudioContext || window.webkitAudioContext
  if (!Context) return null
  if (!captureCtx || captureCtx.state === 'closed') {
    captureCtx = new Context()
  }
  if (captureCtx.state === 'suspended') {
    captureCtx.resume().catch(() => {})
  }
  return captureCtx
}

const releaseHandles = (handles = activeHandles) => {
  handles.forEach((h) => {
    try { h?.mediaSrc?.disconnect() } catch {}
    try { h?.analyser?.disconnect() } catch {}
    h?.stream?.getTracks().forEach((t) => {
      try { t.stop() } catch {}
    })
  })
  if (handles === activeHandles) {
    activeHandles = []
  }
}

const startTestTone = async () => {
  stopTestTone(true)
  const ctx = getPlaybackContext()
  if (!ctx) {
    isPlayingTone.value = false
    return
  }

  try {
    toneGain = ctx.createGain()
    toneGain.gain.setValueAtTime(0.001, ctx.currentTime)
    toneGain.gain.exponentialRampToValueAtTime(0.55, ctx.currentTime + 0.18)
    toneGain.connect(ctx.destination)

    if (!cachedAudioBuffer) {
      const res = await fetch(PROBE_AUDIO_URL)
      if (!res.ok) throw new Error('chime fetch failed')
      const arr = await res.arrayBuffer()
      cachedAudioBuffer = await ctx.decodeAudioData(arr)
    }

    // Play ONCE continuously on its own isolated playback AudioContext while all devices are probed in parallel
    const src = ctx.createBufferSource()
    src.buffer = cachedAudioBuffer
    src.loop = false
    src.connect(toneGain)
    src.start(0)
    toneSource = src
    isPlayingTone.value = true
  } catch {
    // Seamless single continuous C-major calming chime chord fallback
    try {
      if (!toneGain) {
        toneGain = ctx.createGain()
        toneGain.connect(ctx.destination)
      }
      toneGain.gain.cancelScheduledValues(ctx.currentTime)
      toneGain.gain.setValueAtTime(0.001, ctx.currentTime)
      toneGain.gain.exponentialRampToValueAtTime(0.18, ctx.currentTime + 0.18)

      synthOscs = [523.25, 659.25, 783.99].map((freq, idx) => {
        const osc = ctx.createOscillator()
        const g = ctx.createGain()
        osc.type = 'sine'
        osc.frequency.value = freq
        g.gain.value = idx === 0 ? 0.5 : 0.25
        osc.connect(g)
        g.connect(toneGain)
        osc.start()
        return osc
      })
      isPlayingTone.value = true
    } catch {
      isPlayingTone.value = false
    }
  }
}

const stopTestTone = (immediate = false, onFinished = null) => {
  if (fadeTimer) {
    clearTimeout(fadeTimer)
    fadeTimer = null
  }
  const src = toneSource
  const oscs = synthOscs
  const gain = toneGain
  const ctx = playbackCtx
  toneSource = null
  synthOscs = []
  toneGain = null
  isPlayingTone.value = false

  const cleanup = () => {
    try { src?.stop() } catch {}
    try { src?.disconnect() } catch {}
    oscs.forEach((o) => {
      try { o.stop() } catch {}
      try { o.disconnect() } catch {}
    })
    try { gain?.disconnect() } catch {}
    if (typeof onFinished === 'function') onFinished()
  }

  if (!ctx || (!src && oscs.length === 0)) {
    if (typeof onFinished === 'function') onFinished()
    return
  }

  if (immediate || !gain) {
    cleanup()
    return
  }

  // Smooth exponential fade-out (~900ms) into silence BEFORE releasing capture tracks
  try {
    const now = ctx.currentTime
    gain.gain.cancelScheduledValues(now)
    gain.gain.setValueAtTime(Math.max(0.001, gain.gain.value), now)
    gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.9)
    fadeTimer = setTimeout(() => {
      fadeTimer = null
      cleanup()
    }, 950)
  } catch {
    cleanup()
  }
}

const openDeviceHandle = async (deviceId, capCtx) => {
  let stream = null
  try {
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          deviceId: { exact: deviceId },
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
        },
      })
    } catch {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { deviceId } })
    }

    const analyser = capCtx.createAnalyser()
    analyser.fftSize = 256
    const mediaSrc = capCtx.createMediaStreamSource(stream)
    mediaSrc.connect(analyser)
    return {
      ok: true,
      stream,
      mediaSrc,
      analyser,
      buf: new Uint8Array(analyser.frequencyBinCount),
      peak: 0,
    }
  } catch {
    stream?.getTracks().forEach((t) => {
      try { t.stop() } catch {}
    })
    return { ok: false, stream: null, mediaSrc: null, analyser: null, buf: null, peak: 0 }
  }
}

const prepareDeviceList = async () => {
  await props.refreshDevices()
  rows.value = props.devices.map((d) => ({
    deviceId: d.deviceId,
    label: d.label,
    kind: isInternalDriver(d.label) ? 'internal' : 'external',
    status: 'pending',
    peak: 0,
  }))
}

const runScan = async () => {
  if (isScanning.value) return
  cancelScan = false
  isScanning.value = true
  scanDone.value = false
  selectedDriverId.value = ''
  releaseHandles()

  // Unlock playback AudioContext inside the user's click gesture before any awaits
  getPlaybackContext()

  if (rows.value.length === 0) {
    await prepareDeviceList()
    if (cancelScan) {
      isScanning.value = false
      return
    }
  } else {
    rows.value.forEach((r) => {
      r.status = 'pending'
      r.peak = 0
    })
  }

  // Open ALL capture streams FIRST (silently) BEFORE starting the chime so PipeWire/PulseAudio/WASAPI
  // never renegotiates, ducks, or restarts playback while switching between devices!
  const capCtx = getCaptureContext()
  rows.value.forEach((r) => {
    r.status = 'scanning'
  })

  const handles = capCtx
    ? await Promise.all(rows.value.map((r) => openDeviceHandle(r.deviceId, capCtx)))
    : rows.value.map(() => ({ ok: false, stream: null, mediaSrc: null, analyser: null, buf: null, peak: 0 }))

  activeHandles = handles

  if (cancelScan) {
    releaseHandles(handles)
    isScanning.value = false
    return
  }

  // Brief settle delay after all getUserMedia streams are already open
  await new Promise((r) => setTimeout(r, 120))

  // Start the calming chime ONCE - zero getUserMedia/track.stop calls happen while it plays!
  await startTestTone()
  await new Promise((r) => setTimeout(r, 180))

  // Measure every open device simultaneously during the single uninterrupted chime
  const started = performance.now()
  while (performance.now() - started < PROBE_MS && !cancelScan) {
    for (let i = 0; i < handles.length; i++) {
      const h = handles[i]
      if (!h.ok || !h.analyser) continue
      h.analyser.getByteFrequencyData(h.buf)
      let sum = 0
      for (let j = 0; j < h.buf.length; j++) sum += h.buf[j]
      const level = Math.min(100, Math.round((sum / h.buf.length / 128) * 100 * 2))
      if (level > h.peak) {
        h.peak = level
        rows.value[i].peak = level
      }
    }
    await new Promise((r) => setTimeout(r, 50))
  }

  const activeRows = []
  for (let i = 0; i < rows.value.length; i++) {
    const h = handles[i]
    if (!h.ok) {
      rows.value[i].status = 'error'
      rows.value[i].peak = 0
    } else {
      rows.value[i].peak = h.peak
      rows.value[i].status = h.peak >= ACTIVE_PEAK_THRESHOLD ? 'active' : 'silent'
      if (rows.value[i].status === 'active') activeRows.push(rows.value[i])
    }
  }

  // Fade chime out smoothly FIRST, then release capture streams once completely silent
  stopTestTone(false, () => releaseHandles(handles))
  isScanning.value = false
  if (cancelScan) {
    releaseHandles(handles)
    return
  }
  scanDone.value = true

  // Mark every active driver immediately so the Audio Input dropdown shows the verified dot even without clicking
  const allActiveIds = activeRows.map((r) => r.deviceId)
  const internals = activeRows.filter((r) => r.kind === 'internal').sort((a, b) => b.peak - a.peak)
  if (internals.length > 0) {
    selectedDriverId.value = internals[0].deviceId
  }
  if (allActiveIds.length > 0) {
    emit('detected', {
      bestDeviceId: internals[0]?.deviceId ?? null,
      activeDeviceIds: allActiveIds,
    })
  }
}

const pickDriver = (row) => {
  if (isScanning.value) return
  selectedDriverId.value = row.deviceId
  const activeIds = rows.value.filter((r) => r.status === 'active').map((r) => r.deviceId)
  if (!activeIds.includes(row.deviceId)) activeIds.push(row.deviceId)
  emit('detected', {
    bestDeviceId: row.deviceId,
    activeDeviceIds: activeIds,
  })
}

const close = () => {
  cancelScan = true
  isScanning.value = false
  stopTestTone(true)
  releaseHandles()
  emit('update:modelValue', false)
}

const useTabShare = () => {
  cancelScan = true
  isScanning.value = false
  stopTestTone(true)
  releaseHandles()
  emit('switch-tab-mode')
  emit('update:modelValue', false)
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      scanDone.value = false
      selectedDriverId.value = ''
      prepareDeviceList()
    } else {
      cancelScan = true
      isScanning.value = false
      stopTestTone(true)
      releaseHandles()
    }
  },
)

onBeforeUnmount(() => {
  stopTestTone(true)
  releaseHandles()
})
</script>

<template>
  <BaseModal :model-value="modelValue" :label="t('dashboard.probe.title')" transition="crt" @update:model-value="close">
    <div class="rounded-t-3xl border border-white/20 bg-back-prime p-6 text-slate-100 sm:p-7 md:rounded-3xl">
      <div>
        <h2 class="text-xl font-extrabold text-white">{{ t('dashboard.probe.title') }}</h2>
        <p class="mt-1 text-xs leading-relaxed text-slate-200">
          {{ t('dashboard.probe.subLead') }}
          <strong class="text-white">{{ t('dashboard.probe.subInternal') }}</strong>
          {{ t('dashboard.probe.subMid') }}
          <strong class="text-white">{{ t('dashboard.probe.subExternal') }}</strong>
          {{ t('dashboard.probe.subEnd') }}
        </p>
      </div>

      <!-- Sound Warning Banner -->
      <div
        v-if="!isScanning && !scanDone"
        class="mt-4 rounded-2xl border border-amber-400/40 bg-amber-400/12 px-4 py-3 text-xs leading-relaxed text-amber-100"
      >
        <p class="font-bold text-amber-200">{{ t('dashboard.probe.noticeTitle') }}</p>
        <p class="mt-0.5 text-amber-100">{{ t('dashboard.probe.noticeBody') }}</p>
      </div>

      <!-- Playing Chime Status -->
      <div
        v-if="isScanning"
        class="mt-4 flex items-center justify-between rounded-2xl border border-white/20 bg-white/[0.07] px-4 py-2.5 text-xs text-slate-100"
      >
        <span>
          {{ isPlayingTone ? t('dashboard.probe.playingChime') : t('dashboard.probe.scanningDrivers') }}
        </span>
        <span class="text-[11px] font-semibold text-slate-200">{{ t('dashboard.probe.pleaseWait') }}</span>
      </div>

      <!-- Drivers List -->
      <div class="mt-4 flex max-h-[290px] flex-col gap-2 overflow-y-auto pr-1">
        <p v-if="!rows.length && !isScanning" class="rounded-2xl border border-white/15 p-4 text-center text-xs text-slate-200">
          {{ t('dashboard.probe.noDrivers') }}
        </p>

        <button
          v-for="row in rows"
          :key="row.deviceId"
          type="button"
          :disabled="isScanning"
          :class="[
            'flex w-full cursor-pointer items-center justify-between gap-3 rounded-2xl border-2 px-4 py-3 text-left text-xs transition',
            selectedDriverId === row.deviceId
              ? 'border-brand-green/85 bg-brand-green/12 text-white'
              : row.status === 'active'
                ? 'border-white/25 bg-white/[0.05] text-slate-100 hover:border-brand-green/55'
                : row.status === 'scanning'
                  ? 'border-sky-400/50 bg-sky-400/10 text-slate-100'
                  : 'border-white/15 bg-white/[0.03] text-slate-200 hover:border-white/30',
          ]"
          @click="pickDriver(row)"
        >
          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-2">
              <p class="truncate font-semibold text-white">{{ row.label }}</p>
              <span
                :class="[
                  'shrink-0 rounded-md border px-1.5 py-0.5 text-[10px] font-semibold',
                  row.kind === 'internal'
                    ? 'border-brand-green/45 bg-brand-green/15 text-secondary'
                    : 'border-white/20 text-slate-200',
                ]"
              >
                {{ row.kind === 'internal' ? t('dashboard.probe.internal') : t('dashboard.probe.externalMic') }}
              </span>
            </div>
            <div class="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
              <div
                :class="[
                  'h-full rounded-full transition-all duration-150',
                  row.status === 'active' ? 'bg-brand-green' : row.status === 'scanning' ? 'bg-sky-400 animate-pulse' : 'bg-white/25',
                ]"
                :style="{ width: row.status === 'scanning' ? '55%' : `${Math.max(4, row.peak)}%` }"
              />
            </div>
          </div>

          <span class="shrink-0 text-[11px] font-bold text-slate-200">
            <template v-if="selectedDriverId === row.deviceId">
              <span class="text-brand-green">● {{ t('dashboard.probe.selected') }}</span>
            </template>
            <template v-else-if="row.status === 'active'">
              <span class="text-white">{{ t('dashboard.probe.activePeak', { peak: row.peak }) }}</span>
            </template>
            <template v-else-if="row.status === 'scanning'">
              <span class="text-sky-200">{{ t('dashboard.probe.testing') }}</span>
            </template>
            <template v-else-if="row.status === 'error'">
              <span class="text-red-200">{{ t('dashboard.probe.blocked') }}</span>
            </template>
            <template v-else-if="row.status === 'silent'">
              <span class="text-slate-300">{{ t('dashboard.probe.silent') }}</span>
            </template>
            <template v-else>
              <span class="text-slate-300">{{ t('dashboard.probe.ready') }}</span>
            </template>
          </span>
        </button>
      </div>

      <!-- Result Banner: Internal System Sound Found -->
      <div
        v-if="scanDone && activeInternalRows.length > 0"
        class="mt-4 rounded-2xl border border-brand-green/35 bg-brand-green/10 px-4 py-3 text-xs text-slate-100"
      >
        <p class="font-bold text-white">
          {{ t('dashboard.probe.detectedCount', { count: activeInternalRows.length }) }}
          <span v-if="activeExternalRows.length" class="font-normal text-slate-200">
            {{ t('dashboard.probe.ignoredCount', { count: activeExternalRows.length }) }}
          </span>
        </p>
        <p v-if="selectedRow" class="mt-0.5 text-slate-200">
          {{ t('dashboard.probe.selectedDriverHint', { label: selectedRow.label }) }}
        </p>
      </div>

      <!-- Result Banner: No Internal Sound Detected -->
      <div
        v-if="noInternalDetected"
        class="mt-4 rounded-2xl border border-amber-400/40 bg-amber-400/12 px-4 py-3 text-xs leading-relaxed text-amber-100"
        role="alert"
      >
        <p class="font-bold text-amber-200">
          {{ hasAnyInternalDriver ? t('dashboard.probe.noInternalDetected') : t('dashboard.probe.browserHidesDrivers') }}
        </p>
        <p class="mt-0.5 text-amber-100">
          {{
            !hasAnyInternalDriver
              ? t('dashboard.probe.browserBlocksHint')
              : activeExternalRows.length
                ? t('dashboard.probe.onlyExternalHint')
                : t('dashboard.probe.allSilentHint')
          }}
        </p>
      </div>

      <!-- Footer -->
      <div class="mt-6 flex flex-wrap items-center justify-end gap-2.5">
        <BaseButton size="sm" variant="outlineLight" @click="useTabShare">
          {{ t('dashboard.probe.useTabShare') }}
        </BaseButton>
        <button
          v-if="!isScanning"
          type="button"
          class="cursor-pointer rounded-full bg-gradient-to-r from-[#E0F8C7] via-[#c5e5a2] to-[#B7D894] px-5 py-2.5 text-xs font-extrabold text-back-prime shadow-[0_6px_18px_rgba(183,216,148,0.28)] transition-all duration-200 hover:-translate-y-0.5 hover:brightness-108 hover:shadow-[0_10px_24px_rgba(183,216,148,0.45)]"
          @click="runScan"
        >
          {{ scanDone ? t('dashboard.probe.scanAgain') : t('dashboard.probe.startScan') }}
        </button>
        <BaseButton size="sm" variant="ghost" @click="close">
          {{ scanDone ? t('common.done') : t('common.close') }}
        </BaseButton>
      </div>
    </div>
  </BaseModal>
</template>
