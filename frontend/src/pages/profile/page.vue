<script setup>
import { computed, inject, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { authFetch, clearToken } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import { getInitials } from '@/assets/js/format'
import AppLayout from '@/components/layout/AppLayout.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import FormField from '@/components/ui/inputs/FormField.vue'
import Icon from '@/components/ui/icons/Icon.vue'
import PlanTag from '@/components/ui/badges/PlanTag.vue'
import PageSkeleton from '@/components/ui/skeletons/PageSkeleton.vue'
import LogoutConfirmPopover from '@/components/ui/modals/LogoutConfirmPopover.vue'

const TIER_LABELS = {
  free: 'Free',
  pro: 'Pro',
  pro_max: 'Pro Max',
  lifetime: 'Lifetime',
}

const router = useRouter()
const { t } = useI18n()
const updateAppUser = inject('updateAppUser', null)

const user = ref(null)
const isLoading = ref(true)
const isSaving = ref(false)
const isLoggingOut = ref(false)
const successMessage = ref('')
const errorMessage = ref('')

// Change password state (RF-02)
const pwForm = ref({
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
})
const isChangingPassword = ref(false)
const pwSuccessMessage = ref('')
const pwErrorMessage = ref('')

const handleUnauthorized = () => {
  try {
    localStorage.removeItem('fs_cache_user')
  } catch {}
  clearToken()
  router.replace('/login')
}

const readError = async (response, fallback) => {
  try {
    const body = await response.json()
    if (typeof body?.detail === 'string') return body.detail
    if (Array.isArray(body?.detail) && body.detail[0]?.msg) return body.detail[0].msg
  } catch {
    // Body was not JSON, use the fallback.
  }
  return fallback
}

const changePassword = async () => {
  if (isChangingPassword.value) return
  pwSuccessMessage.value = ''
  pwErrorMessage.value = ''

  if (!pwForm.value.currentPassword) {
    pwErrorMessage.value = t('profile.errCurrentPwReq')
    return
  }
  if (pwForm.value.newPassword.length < 8) {
    pwErrorMessage.value = t('profile.errNewPwMin')
    return
  }
  if (pwForm.value.newPassword !== pwForm.value.confirmPassword) {
    pwErrorMessage.value = t('profile.errPwMismatch')
    return
  }

  isChangingPassword.value = true
  try {
    const response = await authFetch('/api/users/change-password', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        current_password: pwForm.value.currentPassword,
        new_password: pwForm.value.newPassword,
      }),
    })
    if (response.status === 401) {
      handleUnauthorized()
      return
    }
    if (!response.ok) {
      pwErrorMessage.value = await readError(response, t('profile.errPwUpdateFailed'))
      return
    }
    pwForm.value = { currentPassword: '', newPassword: '', confirmPassword: '' }
    pwSuccessMessage.value = t('profile.pwUpdateSuccess')
  } catch {
    pwErrorMessage.value = t('auth.errServerUnreachable')
  } finally {
    isChangingPassword.value = false
  }
}

const form = ref({ name: '', phone: '' })

const initials = computed(() => getInitials(user.value?.name ?? '') || '?')
const tierLabel = computed(() => {
  const tier = user.value?.tier ?? ''
  return (
    TIER_LABELS[tier] ??
    tier.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
  )
})

const hasChanges = computed(() => {
  if (!user.value) return false
  return (
    form.value.name.trim() !== user.value.name ||
    form.value.phone.trim() !== user.value.phone
  )
})

const syncForm = (data) => {
  form.value = { name: data.name ?? '', phone: data.phone ?? '' }
}

const loadUser = async () => {
  isLoading.value = true
  errorMessage.value = ''

  try {
    const response = await authFetch('/api/users/me')

    if (response.status === 401) {
      handleUnauthorized()
      return
    }
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`)

    const data = await response.json()
    user.value = data
    syncForm(data)
    updateAppUser?.(data)
  } catch {
    errorMessage.value = t('profile.loadError')
  } finally {
    isLoading.value = false
  }
}

const saveChanges = async () => {
  if (isSaving.value || !user.value) return

  successMessage.value = ''
  errorMessage.value = ''

  const name = form.value.name.trim()
  const phone = form.value.phone.trim()

  if (!name) {
    errorMessage.value = t('profile.errNameEmpty')
    return
  }
  if (!phone) {
    errorMessage.value = t('profile.errPhoneEmpty')
    return
  }

  isSaving.value = true

  try {
    const response = await authFetch('/api/users/me', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, phone }),
    })

    if (response.status === 401) {
      handleUnauthorized()
      return
    }
    if (!response.ok) {
      errorMessage.value = await readError(response, t('profile.errSaveFailed'))
      return
    }

    const updated = await response.json()
    user.value = updated
    syncForm(updated)
    updateAppUser?.(updated)
    try {
      localStorage.setItem('fs_cache_user', JSON.stringify(updated))
    } catch {}
    successMessage.value = t('profile.saveSuccess')
  } catch {
    errorMessage.value = t('auth.errServerUnreachable')
  } finally {
    isSaving.value = false
  }
}

const logoutConfirmOpen = ref(false)

const askLogout = () => {
  logoutConfirmOpen.value = !logoutConfirmOpen.value
}

const logout = async () => {
  if (isLoggingOut.value) return
  isLoggingOut.value = true
  logoutConfirmOpen.value = false

  try {
    await authFetch('/api/auth/logout', { method: 'POST' })
  } catch {
    // Best-effort server logout
  }

  try {
    localStorage.removeItem('fs_cache_user')
  } catch {}
  clearToken()
  router.replace('/login')
}

onMounted(loadUser)
</script>

<template>
  <AppLayout :title="t('profile.title')" :subtitle="t('profile.subtitle')">
    <PageSkeleton v-if="isLoading" variant="profile" :show-header="false" />

    <div
      v-else-if="!user"
      class="rounded-3xl border border-danger/40 bg-danger/10 p-8 text-center"
      role="alert"
    >
      <p class="text-danger">
        {{ errorMessage || t('profile.loadError') }}
      </p>
      <BaseButton class="mt-5" @click="loadUser">{{ t('common.tryAgain') }}</BaseButton>
    </div>

    <div v-else class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
      <!-- Left column: read-only summary -->
      <section
        class="flex flex-col items-center rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 p-8 text-center shadow-[0_14px_34px_rgba(0,0,0,0.24)]"
        :aria-label="t('profile.title')"
      >
        <div
          class="flex h-24 w-24 items-center justify-center rounded-full bg-gradient-to-br from-back-secondary to-brand-green text-3xl font-extrabold tracking-wide text-white shadow-inner"
          aria-hidden="true"
        >
          {{ initials }}
        </div>

        <h2 class="mt-5 max-w-full truncate text-xl font-extrabold text-white">
          {{ user.name }}
        </h2>
        <p class="mt-1 max-w-full truncate text-sm font-medium text-slate-200">
          {{ user.email }}
        </p>

        <dl
          class="mt-6 w-full rounded-2xl border border-white/15 bg-back-prime/70 px-5 py-4 text-left"
        >
          <div class="flex items-center justify-between gap-2">
            <dt class="text-xs font-bold uppercase tracking-wider text-slate-200">
              {{ t('profile.currentPlan') }}
            </dt>
            <PlanTag :label="t('common.active')" />
          </div>
          <dd class="mt-1.5 text-lg font-extrabold text-white">
            {{ tierLabel }}
          </dd>
        </dl>

        <div class="relative mt-6 w-full">
          <BaseButton
            class="inline-flex w-full items-center justify-center gap-2"
            variant="outlineLight"
            :disabled="isLoggingOut"
            :aria-expanded="logoutConfirmOpen"
            @click="askLogout"
          >
            <Icon name="logout" :size="15" />
            {{ isLoggingOut ? t('nav.loggingOut') : t('nav.logout') }}
          </BaseButton>

          <LogoutConfirmPopover
            :open="logoutConfirmOpen"
            :busy="isLoggingOut"
            position-class="top-full left-0 right-0 mt-2"
            @cancel="logoutConfirmOpen = false"
            @confirm="logout"
          />
        </div>
      </section>

      <!-- Right column: editable form -->
      <section
        class="rounded-3xl border border-white/15 bg-gradient-to-b from-back-secondary/55 to-back-secondary/35 p-8 shadow-[0_14px_34px_rgba(0,0,0,0.24)]"
        :aria-label="t('profile.personalInfo')"
      >
        <h2 class="text-lg font-extrabold text-white">{{ t('profile.personalInfo') }}</h2>
        <p class="mt-1 text-sm font-medium text-slate-200">
          {{ t('profile.personalInfoSub') }}
        </p>

        <form class="mt-6 flex flex-col gap-5" novalidate @submit.prevent="saveChanges">
          <FormField
            id="profile-name"
            v-model="form.name"
            :label="t('profile.fullName')"
            type="text"
            :placeholder="t('profile.fullNamePlaceholder')"
            autocomplete="name"
          />

          <FormField
            id="profile-phone"
            v-model="form.phone"
            :label="t('profile.phone')"
            type="tel"
            :placeholder="t('profile.phonePlaceholder')"
            autocomplete="tel"
          />

          <FormField
            id="profile-email"
            :model-value="user.email"
            :label="t('profile.email')"
            type="email"
            disabled
            readonly
          />

          <p
            v-if="successMessage"
            class="rounded-xl border border-brand-green/45 bg-brand-green/15 px-4 py-3 text-sm font-semibold text-secondary"
            role="status"
          >
            {{ successMessage }}
          </p>

          <p
            v-if="errorMessage"
            class="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm font-medium text-danger"
            role="alert"
          >
            {{ errorMessage }}
          </p>

          <div class="flex justify-end">
            <BaseButton
              type="submit"
              class="w-full sm:w-auto"
              :disabled="isSaving || !hasChanges"
            >
              {{ isSaving ? t('common.saving') : t('profile.saveChanges') }}
            </BaseButton>
          </div>
        </form>

        <!-- Change Password (RF-02) -->
        <div class="mt-10 border-t border-white/15 pt-8">
          <h2 class="text-lg font-extrabold text-white">{{ t('profile.changePassword') }}</h2>
          <p class="mt-1 text-sm font-medium text-slate-200">
            {{ t('profile.changePasswordSub') }}
          </p>

          <form class="mt-6 flex flex-col gap-5" novalidate @submit.prevent="changePassword">
            <FormField
              id="profile-current-password"
              v-model="pwForm.currentPassword"
              :label="t('profile.currentPassword')"
              type="password"
              :placeholder="t('profile.currentPasswordPlaceholder')"
              autocomplete="current-password"
            />

            <FormField
              id="profile-new-password"
              v-model="pwForm.newPassword"
              :label="t('profile.newPassword')"
              type="password"
              :placeholder="t('profile.newPasswordPlaceholder')"
              autocomplete="new-password"
            />

            <FormField
              id="profile-confirm-password"
              v-model="pwForm.confirmPassword"
              :label="t('profile.confirmNewPassword')"
              type="password"
              :placeholder="t('profile.confirmNewPasswordPlaceholder')"
              autocomplete="new-password"
            />

            <p
              v-if="pwSuccessMessage"
              class="rounded-xl border border-brand-green/45 bg-brand-green/15 px-4 py-3 text-sm font-semibold text-secondary"
              role="status"
            >
              {{ pwSuccessMessage }}
            </p>

            <p
              v-if="pwErrorMessage"
              class="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm font-medium text-danger"
              role="alert"
            >
              {{ pwErrorMessage }}
            </p>

            <div class="flex justify-end">
              <BaseButton
                type="submit"
                class="w-full sm:w-auto"
                :disabled="isChangingPassword"
              >
                {{ isChangingPassword ? t('profile.updating') : t('profile.updatePassword') }}
              </BaseButton>
            </div>
          </form>
        </div>
      </section>
    </div>
  </AppLayout>
</template>
