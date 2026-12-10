<script setup>
import { computed, ref } from 'vue'
import Icon from '@/components/ui/icons/Icon.vue'
import { useI18n } from '@/assets/js/i18n'

const props = defineProps({
  id: { type: String, required: true },
  label: { type: String, required: true },
  type: {
    type: String,
    default: 'text',
    validator: (v) => ['text', 'email', 'tel', 'password', 'textarea'].includes(v),
  },
  // dark: for navy backgrounds. light: for white or light-blue backgrounds.
  tone: {
    type: String,
    default: 'dark',
    validator: (v) => ['dark', 'light'].includes(v),
  },
  placeholder: { type: String, default: '' },
  autocomplete: { type: String, default: 'off' },
  error: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false },
})

const model = defineModel({ type: String, default: '' })
const { t } = useI18n()

const passwordVisible = ref(false)
const isPasswordField = computed(() => props.type === 'password' && !props.disabled && !props.readonly)
const resolvedType = computed(() => {
  if (props.type === 'password' && passwordVisible.value) return 'text'
  return props.type
})

const tones = {
  dark: {
    label: 'text-slate-100',
    field: 'bg-white/[0.06] text-white placeholder:text-slate-400 focus:border-brand-green focus:bg-white/[0.09]',
    disabledField: 'bg-white/[0.03] text-slate-300 cursor-not-allowed opacity-75',
    border: 'border-white/20 hover:border-white/35',
    eye: 'text-slate-300 hover:bg-white/10 hover:text-white',
  },
  light: {
    label: 'text-back-prime',
    field: 'bg-white text-back-prime placeholder:text-back-prime/45 focus:border-brand-green focus:ring-2 focus:ring-brand-green/25',
    disabledField: 'bg-slate-100 text-back-prime/60 cursor-not-allowed',
    border: 'border-back-prime/20 hover:border-back-prime/40',
    eye: 'text-back-prime/60 hover:bg-back-prime/10 hover:text-back-prime',
  },
}

const fieldClass = computed(() =>
  [
    'w-full rounded-2xl border px-5 text-[15px] transition-colors duration-200 focus:outline-none',
    props.disabled || props.readonly ? tones[props.tone].disabledField : tones[props.tone].field,
    props.error ? 'border-danger' : tones[props.tone].border,
    isPasswordField.value ? 'pr-12' : '',
  ].join(' '),
)
</script>

<template>
  <div class="flex flex-col gap-2">
    <div class="flex items-center justify-between gap-4">
      <label :for="id" :class="['text-sm font-semibold', tones[tone].label]">{{ label }}</label>
      <!-- Optional content on the right of the label row, e.g. "Forgot password?" -->
      <slot name="label-extra" />
    </div>

    <textarea
      v-if="type === 'textarea'"
      :id="id"
      v-model="model"
      rows="5"
      :placeholder="placeholder"
      :disabled="disabled"
      :readonly="readonly"
      :aria-invalid="error ? 'true' : undefined"
      :class="[fieldClass, 'resize-y py-4']"
    />
    <div v-else class="relative">
      <input
        :id="id"
        v-model="model"
        :type="resolvedType"
        :placeholder="placeholder"
        :autocomplete="autocomplete"
        :disabled="disabled"
        :readonly="readonly"
        :aria-invalid="error ? 'true' : undefined"
        :class="[fieldClass, 'h-[54px]']"
      />
      <button
        v-if="isPasswordField"
        type="button"
        :aria-label="passwordVisible ? t('common.hidePassword') : t('common.showPassword')"
        :class="[
          'absolute right-3 top-1/2 flex size-8 -translate-y-1/2 cursor-pointer items-center justify-center rounded-lg transition',
          tones[tone].eye,
        ]"
        @click="passwordVisible = !passwordVisible"
      >
        <Icon :name="passwordVisible ? 'eye-slash' : 'eye'" :size="15" />
      </button>
    </div>

    <p v-if="error" class="text-xs font-medium text-danger">{{ error }}</p>
  </div>
</template>
