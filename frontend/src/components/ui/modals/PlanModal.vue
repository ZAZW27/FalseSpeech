<script setup>
import { ref, watch } from 'vue'
import { useI18n } from '@/assets/js/i18n'
import BaseModal from '@/components/ui/modals/BaseModal.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  plan: { type: Object, required: true },
})

const emit = defineEmits(['update:modelValue', 'confirm'])
const { t } = useI18n()

const confirmed = ref(false)

watch(
  () => props.modelValue,
  (open) => {
    if (open) confirmed.value = false
  },
)

const close = () => emit('update:modelValue', false)

const confirm = () => {
  confirmed.value = true
  emit('confirm', props.plan)
}
</script>

<template>
  <BaseModal :model-value="modelValue" :label="t('planModal.confirmPlan')" @update:model-value="emit('update:modelValue', $event)">
    <div class="p-8">
      <template v-if="!confirmed">
        <p class="text-xs font-bold uppercase tracking-[0.2em] text-brand-green">
          {{ t('planModal.confirmPlan') }}
        </p>
        <h2 class="mt-4 text-2xl font-extrabold text-white">
          {{ t('planModal.switchTo', { name: plan.name }) }}
        </h2>
        <p class="mt-3 text-sm text-slate-200">
          {{ t('planModal.payInfo', { price: plan.price, period: plan.period }) }}
        </p>

        <div class="mt-8 flex flex-col gap-3">
          <BaseButton block @click="confirm">{{ t('planModal.confirm') }}</BaseButton>
          <BaseButton variant="ghost" block size="sm" @click="close">{{ t('common.cancel') }}</BaseButton>
        </div>
      </template>

      <template v-else>
        <p class="text-xs font-bold uppercase tracking-[0.2em] text-brand-green">
          {{ t('planModal.done') }}
        </p>
        <h2 class="mt-4 text-2xl font-extrabold text-white">
          {{ t('planModal.selected', { name: plan.name }) }}
        </h2>
        <p class="mt-3 text-sm text-slate-200">{{ t('planModal.recordedDemo') }}</p>
        <BaseButton variant="outlineLight" block class="mt-8" @click="close">{{ t('common.close') }}</BaseButton>
      </template>
    </div>
  </BaseModal>
</template>
