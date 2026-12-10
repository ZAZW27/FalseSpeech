<script setup>
import { computed } from 'vue'
import { useI18n } from '@/assets/js/i18n'

const props = defineProps({
  devices: { type: Array, default: () => [] },
  verifiedDevices: { type: Array, default: () => [] },
  locked: { type: Boolean, default: false },
})

const mode = defineModel('mode', { type: String, default: 'monitor' })
const selectedDevice = defineModel('selectedDevice', { type: String, default: '' })
const chunkSize = defineModel('chunkSize', { type: Number, default: 10 })

const { t } = useI18n()

const verifiedSet = computed(() => new Set(props.verifiedDevices || []))
const isSelectedVerified = computed(() => verifiedSet.value.has(selectedDevice.value))
const isInternalDriver = (label) =>
  /monitor|loopback|stereo mix|what u hear|blackhole|soundflower|virtual cable|vb-audio/i.test(String(label || ''))

const modes = computed(() => [
  { value: 'monitor', label: t('dashboard.capture.modeA') },
  { value: 'tab', label: t('dashboard.capture.modeB') },
])
</script>

<template>
  <div class="flex flex-col gap-5">
    <fieldset :disabled="locked" class="min-w-0">
      <legend class="mb-2 text-xs font-bold uppercase tracking-wider text-slate-200">
        {{ t('dashboard.capture.modeLegend') }}
      </legend>
      <div class="grid gap-2 sm:grid-cols-2">
        <label v-for="item in modes" :key="item.value" class="cursor-pointer">
          <input v-model="mode" type="radio" name="capture-mode" :value="item.value" class="peer sr-only" />
          <span
            class="flex h-11 items-center justify-center rounded-xl border border-white/20 bg-white/[0.06] px-3 text-center text-xs font-semibold text-slate-200 transition-all duration-200 hover:border-brand-green/55 hover:bg-white/10 hover:text-white peer-checked:border-brand-green/80 peer-checked:bg-brand-green/18 peer-checked:font-bold peer-checked:text-white peer-focus-visible:outline-2 peer-focus-visible:outline-brand-green peer-disabled:opacity-50"
          >
            {{ item.label }}
          </span>
        </label>
      </div>
    </fieldset>

    <!-- Only Mode A needs an input device -->
    <div v-if="mode === 'monitor'" class="flex flex-col gap-2">
      <div class="flex items-center justify-between gap-2">
        <label for="capture-device" class="text-xs font-bold uppercase tracking-wider text-slate-200">
          {{ t('dashboard.capture.audioInput') }}
        </label>
        <span
          v-if="isSelectedVerified"
          class="inline-flex items-center gap-1 rounded-full border border-brand-green/50 bg-brand-green/15 px-2.5 py-0.5 text-[10px] font-bold text-secondary"
        >
          ● {{ t('dashboard.capture.signalVerified') }}
        </span>
      </div>
      <select
        id="capture-device"
        v-model="selectedDevice"
        :disabled="locked"
        class="h-12 w-full rounded-xl border border-white/20 bg-back-prime px-4 text-sm font-medium text-white transition hover:border-brand-green/50 focus:border-brand-green focus:outline-none disabled:opacity-50"
      >
        <option v-if="!devices.length" value="" disabled>{{ t('dashboard.capture.noInputs') }}</option>
        <option
          v-for="device in devices"
          :key="device.deviceId"
          :value="device.deviceId"
          :style="verifiedSet.has(device.deviceId) ? 'color:#B7D894;font-weight:700;' : ''"
        >
          {{ verifiedSet.has(device.deviceId) ? '● ' : '' }}[{{
            isInternalDriver(device.label) ? t('dashboard.capture.internal') : t('dashboard.capture.external')
          }}] {{ device.label }}
        </option>
      </select>
    </div>

    <div class="flex flex-col gap-2">
      <label for="capture-chunk" class="text-xs font-bold uppercase tracking-wider text-slate-200">
        {{ t('dashboard.capture.chunkSize') }}
        <span class="text-sm font-extrabold normal-case tracking-normal text-brand-green">{{ chunkSize }}s</span>
      </label>
      <input
        id="capture-chunk"
        v-model.number="chunkSize"
        type="range"
        min="1"
        max="15"
        step="1"
        class="h-1.5 w-full cursor-pointer accent-brand-green"
      />
    </div>
  </div>
</template>
