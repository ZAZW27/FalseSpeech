<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

const props = defineProps({
  variant: {
    type: String,
    default: 'primary',
    validator: (v) => ['primary', 'dark', 'outline', 'outlineLight', 'ghost'].includes(v),
  },
  size: {
    type: String,
    default: 'md',
    validator: (v) => ['sm', 'md', 'lg'].includes(v),
  },
  to: { type: [String, Object], default: null },
  href: { type: String, default: null },
  type: { type: String, default: 'button' },
  block: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
})

const tag = computed(() => {
  if (props.to) return RouterLink
  if (props.href) return 'a'
  return 'button'
})

const variants = {
  primary:
    'bg-gradient-to-r from-[#E0F8C7] via-[#c7e7a5] to-[#B7D894] text-back-prime shadow-[0_8px_24px_rgba(183,216,148,0.28)] hover:-translate-y-0.5 hover:brightness-108 hover:shadow-[0_14px_32px_rgba(183,216,148,0.48)] active:translate-y-0 active:brightness-98',
  dark:
    'border border-back-prime bg-back-prime text-white shadow-[0_6px_18px_rgba(32,39,52,0.2)] hover:-translate-y-0.5 hover:border-back-secondary hover:bg-[#2c364d] hover:shadow-[0_12px_28px_rgba(32,39,52,0.36)] active:translate-y-0',
  outline:
    'border-2 border-back-prime/80 bg-transparent text-back-prime hover:-translate-y-0.5 hover:border-back-prime hover:bg-back-prime hover:text-white hover:shadow-[0_10px_24px_rgba(32,39,52,0.2)] active:translate-y-0',
  outlineLight:
    'border border-white/30 bg-white/[0.04] text-white hover:-translate-y-0.5 hover:border-brand-green/70 hover:bg-brand-green/15 hover:text-secondary hover:shadow-[0_8px_22px_rgba(183,216,148,0.18)] active:translate-y-0',
  ghost:
    'border border-transparent text-slate-200 hover:border-white/15 hover:bg-white/10 hover:text-white active:bg-white/15',
}

const sizes = {
  sm: 'h-10 px-5 text-sm',
  md: 'h-12 px-6 text-sm',
  lg: 'h-[50px] px-8 text-[15px]',
}
</script>

<template>
  <component
    :is="tag"
    :to="to"
    :href="href"
    :type="tag === 'button' ? type : undefined"
    :disabled="tag === 'button' ? disabled : undefined"
    :class="[
      'inline-flex cursor-pointer select-none items-center justify-center gap-2 rounded-full font-bold transition-all duration-200 disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50',
      variants[variant],
      sizes[size],
      block ? 'w-full' : '',
    ]"
  >
    <slot />
  </component>
</template>
