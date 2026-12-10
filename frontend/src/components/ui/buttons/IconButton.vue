<script setup>
import Icon from '@/components/ui/icons/Icon.vue'

defineProps({
  icon: { type: String, required: true },
  label: { type: String, required: true },
  size: { type: Number, default: 42 },
  iconSize: { type: Number, default: 20 },
})

defineEmits(['click'])
</script>

<template>
  <button
    type="button"
    :aria-label="label"
    :style="{ width: `${size}px`, height: `${size}px` }"
    class="inline-flex cursor-pointer items-center justify-center rounded-full border border-white/25 bg-white/[0.04] text-white transition-all duration-200 hover:-translate-y-0.5 hover:border-brand-green/70 hover:bg-brand-green/15 hover:text-brand-green hover:shadow-[0_6px_18px_rgba(183,216,148,0.2)] active:translate-y-0"
    @click="$emit('click', $event)"
  >
    <Icon :name="icon" :size="iconSize" />
  </button>
</template>
