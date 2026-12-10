<script setup>
import { useI18n } from '@/assets/js/i18n'

defineProps({
  // light: for white auth cards; dark: for navy landing header, sidebar, and app pages
  tone: {
    type: String,
    default: 'dark',
    validator: (v) => ['dark', 'light'].includes(v),
  },
  compact: { type: Boolean, default: false },
})

const { lang, setLang, t } = useI18n()
</script>

<template>
  <div
    role="group"
    :aria-label="t('common.language')"
    :class="[
      'inline-flex shrink-0 items-center rounded-full border p-0.5 transition-colors duration-200',
      tone === 'light'
        ? 'border-back-prime/20 bg-slate-100 text-back-prime'
        : 'border-white/25 bg-white/[0.06] text-slate-200 backdrop-blur-sm hover:border-brand-green/50',
    ]"
  >
    <button
      type="button"
      :aria-pressed="lang === 'id'"
      :class="[
        'cursor-pointer rounded-full font-bold tracking-wide transition-all duration-200',
        compact ? 'px-2.5 py-1 text-[11px]' : 'px-3 py-1 text-xs',
        lang === 'id'
          ? 'bg-gradient-to-r from-[#E0F8C7] to-[#B7D894] text-back-prime shadow-xs'
          : tone === 'light'
            ? 'text-back-prime/70 hover:bg-back-prime/10 hover:text-back-prime'
            : 'text-slate-200 hover:bg-white/10 hover:text-white',
      ]"
      @click="setLang('id')"
    >
      ID
    </button>
    <button
      type="button"
      :aria-pressed="lang === 'en'"
      :class="[
        'cursor-pointer rounded-full font-bold tracking-wide transition-all duration-200',
        compact ? 'px-2.5 py-1 text-[11px]' : 'px-3 py-1 text-xs',
        lang === 'en'
          ? 'bg-gradient-to-r from-[#E0F8C7] to-[#B7D894] text-back-prime shadow-xs'
          : tone === 'light'
            ? 'text-back-prime/70 hover:bg-back-prime/10 hover:text-back-prime'
            : 'text-slate-200 hover:bg-white/10 hover:text-white',
      ]"
      @click="setLang('en')"
    >
      EN
    </button>
  </div>
</template>
