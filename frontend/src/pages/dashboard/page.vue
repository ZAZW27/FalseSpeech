<script setup>
import { computed } from 'vue'
import { useI18n } from '@/assets/js/i18n'
import AppLayout from '@/components/layout/AppLayout.vue'
import FreeListener from '@/components/dashboard/FreeListener.vue'
import PaidDashboard from '@/components/dashboard/PaidDashboard.vue'

const { t } = useI18n()

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return t('dashboard.goodMorning')
  if (hour < 18) return t('dashboard.goodAfternoon')
  return t('dashboard.goodEvening')
})
</script>

<template>
  <AppLayout>
    <template #topbar="{ user }">
      <h1 class="text-3xl font-extrabold tracking-tight text-white lg:text-[32px]">
        {{ t('dashboard.title') }}
      </h1>
      <p class="mt-1.5 text-sm font-medium text-slate-200">
        {{ t('dashboard.greetingSub', { greeting, name: user.name }) }}
      </p>
    </template>

    <template #default="{ user, updateQuota }">
      <FreeListener v-if="user.tier === 'free'" :user="user" :update-quota="updateQuota" />
      <PaidDashboard v-else :user="user" :update-quota="updateQuota" />
    </template>
  </AppLayout>
</template>
