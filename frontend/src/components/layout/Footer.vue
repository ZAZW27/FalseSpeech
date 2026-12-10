<script setup>
import { brand } from '@/assets/data/site'
import { useI18n } from '@/assets/js/i18n'
import SectionHeader from '@/components/ui/sections/SectionHeader.vue'
import ContactForm from '@/components/ui/forms/ContactForm.vue'

const { t } = useI18n()
</script>

<template>
  <footer
    id="contact"
    class="flex min-h-svh flex-col items-stretch justify-around border-t border-white/10 bg-back-prime py-24"
  >
    <div
      class="mx-auto flex w-full max-w-[1440px] flex-col gap-12 px-6 py-16 md:py-24 lg:flex-row lg:gap-20 lg:px-12 xl:px-20"
    >
      <div class="lg:w-1/3">
        <SectionHeader
          :eyebrow="t('contact.eyebrow')"
          :title="t('contact.title')"
          :description="t('contact.description')"
        />
      </div>

      <div class="lg:w-2/3">
        <ContactForm />
      </div>
    </div>

    <div class="mt-auto border-t border-white/10">
      <div
        class="mx-auto flex w-full max-w-[1440px] flex-col gap-3 px-6 py-8 md:flex-row md:items-center md:justify-between lg:px-12 xl:px-20"
      >
        <p class="text-lg font-bold text-white">{{ brand.name }}</p>
        <p class="text-sm text-slate-200">
          &copy; {{ brand.copyrightYear }} {{ brand.name }}.
          {{ brand.footerNote }}
        </p>
      </div>
    </div>
  </footer>
</template>
