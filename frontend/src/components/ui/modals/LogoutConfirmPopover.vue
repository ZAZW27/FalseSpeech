<script setup>
import { useI18n } from '@/assets/js/i18n'

defineProps({
  open: { type: Boolean, default: false },
  busy: { type: Boolean, default: false },
  positionClass: { type: String, default: 'bottom-full left-0 right-0 mb-2' },
})

defineEmits(['cancel', 'confirm'])

const { t } = useI18n()
</script>

<template>
  <Transition name="modal-fade">
    <div
      v-if="open"
      role="menu"
      :class="[
        'absolute z-50 rounded-2xl border border-white/20 bg-back-prime p-4 text-left shadow-[0_18px_45px_rgba(0,0,0,0.6)]',
        positionClass,
      ]"
    >
      <p class="text-xs font-extrabold text-white">{{ t('logoutPopover.title') }}</p>
      <p class="mt-1 text-xs leading-relaxed text-slate-200">{{ t('logoutPopover.subtitle') }}</p>
      <div class="mt-3.5 flex items-center justify-end gap-2">
        <button
          type="button"
          class="cursor-pointer rounded-xl border border-white/25 bg-white/[0.06] px-3 py-1.5 text-xs font-bold text-slate-100 transition hover:border-white/45 hover:bg-white/15 hover:text-white"
          @click="$emit('cancel')"
        >
          {{ t('common.cancel') }}
        </button>
        <button
          type="button"
          :disabled="busy"
          class="cursor-pointer rounded-xl border border-red-400/50 bg-red-500/25 px-3 py-1.5 text-xs font-bold text-red-100 transition hover:border-red-400/80 hover:bg-red-500/40 disabled:opacity-50"
          @click="$emit('confirm')"
        >
          {{ busy ? t('logoutPopover.busy') : t('logoutPopover.confirm') }}
        </button>
      </div>
    </div>
  </Transition>
</template>
