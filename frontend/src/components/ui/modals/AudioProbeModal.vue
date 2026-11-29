<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import BaseModal from '@/components/ui/modals/BaseModal.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'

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
  <BaseModal :model-value="modelValue" label="Auto-detect audio driver" transition="crt" @update:model-value="close">
    <div class="rounded-t-3xl border-2 border-back-secondary bg-back-prime p-6 text-slate-100 sm:p-7 md:rounded-3xl">
      <div>
        <h2 class="text-xl font-extrabold text-slate-100">Auto-Detect Audio Input</h2>
        <p class="mt-1 text-xs leading-relaxed text-slate-400">
          Tests every audio driver on your computer to separate <strong class="text-slate-200">Internal (System)</strong>
          audio from <strong class="text-slate-200">External (Microphone)</strong> inputs.
        </p>
      </div>

      <!-- Sound Warning Banner (shown before scan starts) -->
      <div
        v-if="!isScanning && !scanDone"
        class="mt-4 rounded-2xl border border-amber-400/35 bg-amber-400/10 px-4 py-3 text-xs leading-relaxed text-amber-100"
      >
        <p class="font-bold text-amber-200">Sound Notice</p>
        <p class="mt-0.5 text-amber-100/90">
          Clicking <strong>Start Scan</strong> will play a sound to help detect working internal drivers.
        </p>
      </div>

      <!-- Playing Chime Status -->
      <div
        v-if="isScanning"
        class="mt-4 flex items-center justify-between rounded-2xl border border-white/15 bg-white/5 px-4 py-2.5 text-xs text-slate-200"
      >
        <span>
          {{ isPlayingTone ? 'Playing calm test chime and scanning drivers...' : 'Scanning audio drivers...' }}
        </span>
        <span class="text-[11px] font-medium text-slate-400">Please wait</span>
      </div>

      <!-- Drivers List -->
      <div class="mt-4 flex max-h-[290px] flex-col gap-2 overflow-y-auto pr-1">
        <p v-if="!rows.length && !isScanning" class="rounded-2xl border border-white/10 p-4 text-center text-xs text-slate-400">
          No audio input drivers exposed by this browser. Use Tab / System Share below.
        </p>

        <button
          v-for="row in rows"
          :key="row.deviceId"
          type="button"
          :disabled="isScanning"
          :class="[
            'flex w-full items-center justify-between gap-3 rounded-2xl border-2 px-4 py-3 text-left text-xs transition',
            selectedDriverId === row.deviceId
              ? 'border-brand-green/80 bg-white/[0.06] text-slate-100'
              : row.status === 'active'
                ? 'border-white/25 bg-white/[0.04] text-slate-100 hover:border-white/40'
                : row.status === 'scanning'
                  ? 'border-sky-400/50 bg-sky-400/10 text-slate-100'
                  : 'border-white/10 bg-white/[0.02] text-slate-400 hover:border-white/20',
          ]"
          @click="pickDriver(row)"
        >
          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-2">
              <p class="truncate font-semibold text-slate-100">{{ row.label }}</p>
              <span
                :class="[
                  'shrink-0 rounded-md border px-1.5 py-0.5 text-[10px] font-semibold',
                  row.kind === 'internal'
                    ? 'border-white/20 text-slate-200'
                    : 'border-white/10 text-slate-400',
                ]"
              >
                {{ row.kind === 'internal' ? 'Internal' : 'External Mic' }}
              </span>
            </div>
            <div class="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
              <div
                :class="[
                  'h-full rounded-full transition-all duration-150',
                  row.status === 'active' ? 'bg-brand-green' : row.status === 'scanning' ? 'bg-sky-400 animate-pulse' : 'bg-white/20',
                ]"
                :style="{ width: row.status === 'scanning' ? '55%' : `${Math.max(4, row.peak)}%` }"
              />
            </div>
          </div>

          <span class="shrink-0 text-[11px] font-semibold text-slate-300">
            <template v-if="selectedDriverId === row.deviceId">
              <span class="text-brand-green">● Selected</span>
            </template>
            <template v-else-if="row.status === 'active'">
              <span class="text-slate-100">Active ({{ row.peak }}%)</span>
            </template>
            <template v-else-if="row.status === 'scanning'">
              <span class="text-sky-300">Testing...</span>
            </template>
            <template v-else-if="row.status === 'error'">
              <span class="text-red-300">Blocked</span>
            </template>
            <template v-else-if="row.status === 'silent'">
              <span class="text-slate-500">Silent</span>
            </template>
            <template v-else>
              <span class="text-slate-500">Ready</span>
            </template>
          </span>
        </button>
      </div>

      <!-- Result Banner: Internal System Sound Found -->
      <div
        v-if="scanDone && activeInternalRows.length > 0"
        class="mt-4 rounded-2xl border border-white/15 bg-white/[0.04] px-4 py-3 text-xs text-slate-200"
      >
        <p class="font-semibold text-slate-100">
          Detected {{ activeInternalRows.length }} internal system driver{{ activeInternalRows.length === 1 ? '' : 's' }}
          <span v-if="activeExternalRows.length" class="font-normal text-slate-400">
            (ignored {{ activeExternalRows.length }} external mic{{ activeExternalRows.length === 1 ? '' : 's' }})
          </span>
        </p>
        <p v-if="selectedRow" class="mt-0.5 text-slate-400">
          Selected: <strong class="text-slate-200">{{ selectedRow.label }}</strong>. You can also click any driver above to choose it, then click Close.
        </p>
      </div>

      <!-- Result Banner: No Internal Sound Detected -->
      <div
        v-if="noInternalDetected"
        class="mt-4 rounded-2xl border border-amber-400/35 bg-amber-400/10 px-4 py-3 text-xs leading-relaxed text-amber-100"
        role="alert"
      >
        <p class="font-bold text-amber-200">
          {{ hasAnyInternalDriver ? 'No internal system sound detected.' : 'Browser hides internal audio drivers.' }}
        </p>
        <p class="mt-0.5 text-amber-100/90">
          {{
            !hasAnyInternalDriver
              ? 'Brave, Chrome, and Edge block direct system loopback drivers by default. Click Use Tab / System Share below and enable "Share audio" to listen to system sound.'
              : activeExternalRows.length
                ? 'Only an external microphone picked up sound. Check that your output is unmuted and click Scan Again, or use Tab / System Share.'
                : 'All internal drivers were silent. Unmute your speakers or headphones and click Scan Again, or use Tab / System Share.'
          }}
        </p>
      </div>

      <!-- Footer (never auto-closes; user clicks Close when done) -->
      <div class="mt-6 flex flex-wrap items-center justify-end gap-2.5">
        <BaseButton size="sm" variant="outlineLight" @click="useTabShare">
          Use Tab / System Share
        </BaseButton>
        <button
          v-if="!isScanning"
          type="button"
          class="rounded-xl bg-gradient-to-r from-[#b7d894] via-[#c3e2a2] to-[#a7cb82] px-4 py-2 text-xs font-bold text-back-prime shadow-sm transition hover:brightness-105"
          @click="runScan"
        >
          {{ scanDone ? 'Scan Again' : 'Start Scan' }}
        </button>
        <BaseButton size="sm" variant="ghost" @click="close">
          {{ scanDone ? 'Done' : 'Close' }}
        </BaseButton>
      </div>
    </div>
  </BaseModal>
</template>
