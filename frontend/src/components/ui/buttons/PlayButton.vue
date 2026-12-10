<script setup>
import { computed } from 'vue'

const props = defineProps({
  size: {
    type: String,
    default: 'lg',
    validator: (v) => ['sm', 'md', 'lg', 'xl'].includes(v),
  },
  // playing swaps the concentric record icon for an active stop square + recording glow.
  playing: { type: Boolean, default: false },
  // Pulsing outer ring. On by default (landing hero), dashboard ties it to playing.
  pulse: { type: Boolean, default: true },
  label: { type: String, default: 'Start recording' },
})

defineEmits(['click'])

const sizes = {
  sm: {
    wrap: 'size-[104px]',
    ring: 'inset-[10%]',
    disc: 'inset-[20%]',
    icon: 30,
    idleGlow: 'shadow-[0_0_28px_rgba(183,216,148,0.45)] group-hover:shadow-[0_0_40px_rgba(224,248,199,0.75)]',
    recGlow: 'shadow-[0_0_32px_rgba(255,150,161,0.55)] group-hover:shadow-[0_0_44px_rgba(255,150,161,0.8)]',
  },
  md: {
    wrap: 'size-[96px] md:size-[120px]',
    ring: 'inset-[12px]',
    disc: 'inset-[24px]',
    icon: 32,
    idleGlow: 'shadow-[0_0_32px_rgba(183,216,148,0.45)] group-hover:shadow-[0_0_46px_rgba(224,248,199,0.75)]',
    recGlow: 'shadow-[0_0_36px_rgba(255,150,161,0.55)] group-hover:shadow-[0_0_50px_rgba(255,150,161,0.8)]',
  },
  lg: {
    wrap: 'size-[94px] md:size-[122px] xl:size-[152px]',
    ring: 'inset-[10%]',
    disc: 'inset-[20%]',
    icon: 38,
    idleGlow: 'shadow-[0_0_34px_rgba(183,216,148,0.48)] group-hover:shadow-[0_0_52px_rgba(224,248,199,0.8)]',
    recGlow: 'shadow-[0_0_38px_rgba(255,150,161,0.58)] group-hover:shadow-[0_0_54px_rgba(255,150,161,0.85)]',
  },
  xl: {
    wrap: 'size-[200px] sm:size-[260px]',
    ring: 'inset-[10%]',
    disc: 'inset-[20%]',
    icon: 72,
    idleGlow: 'shadow-[0_0_85px_rgba(183,216,148,0.52)] group-hover:shadow-[0_0_110px_rgba(224,248,199,0.82)]',
    recGlow: 'shadow-[0_0_90px_rgba(255,150,161,0.6)] group-hover:shadow-[0_0_115px_rgba(255,150,161,0.85)]',
  },
}

const s = computed(() => sizes[props.size])
</script>

<template>
  <button
    type="button"
    :aria-label="label"
    :aria-pressed="playing"
    :class="[
      'group relative shrink-0 cursor-pointer rounded-full transition-transform duration-200 active:scale-95',
      s.wrap,
    ]"
    @click="$emit('click', $event)"
  >
    <span
      v-if="pulse || playing"
      :class="[
        'absolute inset-0 animate-pulse-ring rounded-full border-2',
        playing ? 'border-danger/60' : 'border-lime-400/45',
      ]"
    />
    <span
      :class="[
        'absolute inset-0 rounded-full border transition-colors duration-200',
        playing
          ? 'border-danger/45 bg-danger/10 group-hover:border-danger/75 group-hover:bg-danger/15'
          : 'border-lime-300/35 bg-lime-200/5 group-hover:border-lime-300/70 group-hover:bg-lime-200/15',
      ]"
    />
    <span
      :class="[
        'absolute rounded-full border transition-colors duration-200',
        playing
          ? 'border-danger/55 bg-danger/15 group-hover:border-danger/85'
          : 'border-lime-300/45 bg-lime-200/10 group-hover:border-lime-200/80',
        s.ring,
      ]"
    />
    <span
      :class="[
        'absolute flex items-center justify-center rounded-full transition-all duration-200 group-hover:scale-108',
        playing
          ? 'bg-gradient-to-br from-[#ffb2ba] via-[#ff96a1] to-[#ff7b89] text-back-prime'
          : 'bg-gradient-to-br from-[#E0F8C7] via-[#c3e59f] to-[#a9cf82] text-back-prime group-hover:brightness-105',
        s.disc,
        playing ? s.recGlow : s.idleGlow,
      ]"
    >
      <!-- Active recording: rounded stop square -->
      <svg
        v-if="playing"
        viewBox="0 0 64 64"
        :width="s.icon"
        :height="s.icon"
        fill="none"
        aria-hidden="true"
        class="shrink-0 transition-transform duration-200 group-hover:scale-105"
      >
        <rect x="16" y="16" width="32" height="32" rx="7" fill="currentColor" />
      </svg>

      <!-- Idle: concentric circle-inside-circle recording symbol -->
      <svg
        v-else
        viewBox="0 0 64 64"
        :width="s.icon"
        :height="s.icon"
        fill="none"
        aria-hidden="true"
        class="shrink-0 transition-transform duration-200 group-hover:scale-105"
      >
        <circle cx="32" cy="32" r="25" stroke="currentColor" stroke-width="5.5" />
        <circle cx="32" cy="32" r="14.5" fill="currentColor" />
      </svg>
    </span>
  </button>
</template>
