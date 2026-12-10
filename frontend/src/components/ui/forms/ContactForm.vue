<script setup>
import { reactive, ref } from 'vue'
import { useI18n } from '@/assets/js/i18n'
import FormField from '@/components/ui/inputs/FormField.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'

const { t } = useI18n()

const form = reactive({ name: '', email: '', message: '' })
const errors = reactive({ name: '', email: '', message: '' })
const submitted = ref(false)

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

const validate = () => {
  errors.name = form.name.trim() ? '' : t('contact.errName')
  errors.email = emailPattern.test(form.email) ? '' : t('contact.errEmail')
  errors.message = form.message.trim().length >= 10 ? '' : t('contact.errMessage')
  return !errors.name && !errors.email && !errors.message
}

const submit = () => {
  if (!validate()) return
  submitted.value = true
}

const reset = () => {
  form.name = ''
  form.email = ''
  form.message = ''
  submitted.value = false
}
</script>

<template>
  <div class="rounded-3xl border border-white/15 bg-white/[0.05] p-6 shadow-[0_18px_40px_rgba(0,0,0,0.25)] md:p-10">
    <div v-if="submitted" class="flex flex-col items-start gap-4" role="status">
      <p class="text-xs font-bold uppercase tracking-[0.2em] text-brand-green">
        {{ t('contact.sentEyebrow') }}
      </p>
      <h2 class="text-2xl font-extrabold text-white">
        {{ t('contact.thankYou', { name: form.name }) }}
      </h2>
      <p class="text-slate-200">
        {{ t('contact.sentReply', { email: form.email }) }}
      </p>
      <BaseButton variant="outlineLight" @click="reset">
        {{ t('contact.sendAnother') }}
      </BaseButton>
    </div>

    <form v-else class="flex flex-col gap-6" novalidate @submit.prevent="submit">
      <FormField
        id="contact-name"
        v-model="form.name"
        :label="t('contact.nameLabel')"
        :placeholder="t('contact.namePlaceholder')"
        autocomplete="name"
        :error="errors.name"
      />
      <FormField
        id="contact-email"
        v-model="form.email"
        type="email"
        :label="t('contact.emailLabel')"
        :placeholder="t('contact.emailPlaceholder')"
        autocomplete="email"
        :error="errors.email"
      />
      <FormField
        id="contact-message"
        v-model="form.message"
        type="textarea"
        :label="t('contact.messageLabel')"
        :placeholder="t('contact.messagePlaceholder')"
        :error="errors.message"
      />

      <BaseButton type="submit" size="lg" class="self-start">
        {{ t('contact.submit') }}
      </BaseButton>
    </form>
  </div>
</template>
