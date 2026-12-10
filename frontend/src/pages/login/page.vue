<script setup>
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { API_BASE } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import AuthLayout from '@/components/layout/AuthLayout.vue'
import BrandPanel from '@/pages/login/BrandPanel.vue'
import FormField from '@/components/ui/inputs/FormField.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import LanguageToggle from '@/components/ui/buttons/LanguageToggle.vue'
import BaseModal from '@/components/ui/modals/BaseModal.vue'
import Icon from '@/components/ui/icons/Icon.vue'

const API_URL = `${API_BASE}/api/auth/login`
const TOKEN_KEY = 'access_token'

const router = useRouter()
const { t } = useI18n()

const email = ref('')
const password = ref('')
const isLoading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

const submit = async () => {
  if (isLoading.value) return
  errorMessage.value = ''
  successMessage.value = ''

  if (!email.value.trim() || !password.value) {
    errorMessage.value = t('auth.errLoginRequired')
    return
  }

  isLoading.value = true

  try {
    const response = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email_or_phone: email.value.trim(),
        password: password.value,
      }),
    })

    const data = await response.json().catch(() => null)

    if (!response.ok) {
      errorMessage.value =
        typeof data?.detail === 'string' ? data.detail : t('auth.errLoginFailed')
      return
    }

    localStorage.setItem(TOKEN_KEY, data.access_token)
    await router.push('/dashboard')
  } catch {
    errorMessage.value = t('auth.errServerUnreachable')
  } finally {
    isLoading.value = false
  }
}

// ---------- Forgot password (modal, 2 steps) ----------
const forgotOpen = ref(false)
const forgotStep = ref('email')
const forgotEmail = ref('')
const otpCode = ref('')
const newPassword = ref('')
const forgotLoading = ref(false)
const forgotError = ref('')
const forgotInfo = ref('')

const openForgot = () => {
  forgotStep.value = 'email'
  forgotEmail.value = email.value.includes('@') ? email.value.trim() : ''
  otpCode.value = ''
  newPassword.value = ''
  forgotError.value = ''
  forgotInfo.value = ''
  forgotOpen.value = true
}

const postJson = async (path, payload) => {
  const response = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  const data = await response.json().catch(() => null)

  if (response.ok) return data
  if (response.status === 429) throw new Error(t('auth.errTooManyAttempts'))
  if (typeof data?.detail === 'string') throw new Error(data.detail)
  if (response.status === 422) throw new Error(t('auth.errCheckValues'))
  throw new Error(t('auth.errSomethingWrong'))
}

const sendCode = async () => {
  if (forgotLoading.value) return
  forgotError.value = ''
  forgotInfo.value = ''

  if (!forgotEmail.value.trim()) {
    forgotError.value = t('auth.errEnterEmail')
    return
  }

  forgotLoading.value = true
  try {
    await postJson('/api/auth/forgot-password', { email: forgotEmail.value.trim() })
    forgotStep.value = 'reset'
    forgotInfo.value = t('auth.infoOtpSent')
  } catch (error) {
    forgotError.value =
      error.message === 'Failed to fetch' ? t('auth.errServerUnreachable') : error.message
  } finally {
    forgotLoading.value = false
  }
}

const resetPassword = async () => {
  if (forgotLoading.value) return
  forgotError.value = ''
  forgotInfo.value = ''

  if (!/^\d{6}$/.test(otpCode.value.trim())) {
    forgotError.value = t('auth.errOtpSixDigits')
    return
  }
  if (newPassword.value.length < 8) {
    forgotError.value = t('auth.errNewPwMin')
    return
  }

  forgotLoading.value = true
  try {
    await postJson('/api/auth/reset-password', {
      email: forgotEmail.value.trim(),
      otp_code: otpCode.value.trim(),
      new_password: newPassword.value,
    })

    email.value = forgotEmail.value.trim()
    password.value = ''
    errorMessage.value = ''
    successMessage.value = t('auth.pwChangedSuccess')
    forgotOpen.value = false
  } catch (error) {
    forgotError.value =
      error.message === 'Failed to fetch' ? t('auth.errServerUnreachable') : error.message
  } finally {
    forgotLoading.value = false
  }
}

const backToEmailStep = () => {
  forgotStep.value = 'email'
  forgotError.value = ''
  forgotInfo.value = ''
  otpCode.value = ''
  newPassword.value = ''
}
</script>

<template>
  <AuthLayout>
    <template #brand>
      <BrandPanel />
    </template>

    <div
      class="rounded-[28px] border border-back-prime/10 bg-white p-6 shadow-[0_20px_60px_rgba(7,20,51,0.08)] sm:p-[45px]"
    >
      <div class="flex items-center justify-between gap-3">
        <p class="text-xs font-bold uppercase tracking-[0.2em] text-[#2f6b5e]">
          {{ t('auth.welcomeBack') }}
        </p>
        <LanguageToggle tone="light" compact />
      </div>

      <h1 class="mt-2.5 text-[28px] font-extrabold leading-tight text-back-prime sm:text-[32px]">
        {{ t('auth.loginTitle') }}
      </h1>
      <p class="mt-3 text-sm text-back-prime/75">
        {{ t('auth.noAccount') }}
        <RouterLink to="/register" class="font-bold text-blue-600 transition hover:text-blue-700 hover:underline">
          {{ t('nav.signUp') }}
        </RouterLink>
      </p>

      <form class="mt-8 flex flex-col gap-6" novalidate @submit.prevent="submit">
        <FormField
          id="login-email"
          v-model="email"
          tone="light"
          :label="t('auth.emailOrPhoneLabel')"
          :placeholder="t('auth.emailPlaceholder')"
          autocomplete="username"
        />

        <FormField
          id="login-password"
          v-model="password"
          tone="light"
          type="password"
          :label="t('auth.passwordLabel')"
          :placeholder="t('auth.passwordPlaceholder')"
          autocomplete="current-password"
        >
          <template #label-extra>
            <button
              type="button"
              class="cursor-pointer text-[13px] font-semibold text-blue-600 transition hover:text-blue-700 hover:underline"
              @click="openForgot"
            >
              {{ t('auth.forgotPasswordLink') }}
            </button>
          </template>
        </FormField>

        <p
          v-if="successMessage"
          class="rounded-xl border border-brand-green/50 bg-brand-green/15 px-4 py-3 text-sm font-medium text-back-prime"
          role="status"
        >
          {{ successMessage }}
        </p>

        <p
          v-if="errorMessage"
          class="rounded-xl border border-red-400/40 bg-red-50 px-4 py-3 text-sm font-medium text-red-600"
          role="alert"
        >
          {{ errorMessage }}
        </p>

        <BaseButton type="submit" variant="dark" size="lg" block class="!h-[54px]" :disabled="isLoading">
          {{ isLoading ? t('auth.loggingIn') : t('auth.loginBtn') }}
        </BaseButton>
      </form>

      <p class="mt-6 flex items-center justify-center gap-2 text-center text-[13px] text-back-prime/65">
        <span class="text-[#2f6b5e]"><Icon name="shield" :size="16" /></span>
        {{ t('common.privacyNote') }}
      </p>
    </div>

    <!-- Forgot password -->
    <BaseModal v-model="forgotOpen" :label="t('auth.forgotModalTitle2')">
      <div class="rounded-t-3xl bg-white p-6 text-back-prime sm:p-8 md:rounded-3xl">
        <div class="flex items-start justify-between gap-4">
          <div>
            <p class="text-xs font-bold uppercase tracking-[0.2em] text-[#2f6b5e]">
              {{ t('auth.stepOfTwo', { step: forgotStep === 'email' ? 1 : 2 }) }}
            </p>
            <h2 class="mt-2 text-2xl font-extrabold">
              {{ forgotStep === 'email' ? t('auth.forgotModalTitle1') : t('auth.forgotModalTitle2') }}
            </h2>
          </div>
          <button
            type="button"
            class="flex size-9 shrink-0 cursor-pointer items-center justify-center rounded-full text-back-prime/60 transition hover:bg-back-prime/10 hover:text-back-prime"
            :aria-label="t('common.close')"
            @click="forgotOpen = false"
          >
            <Icon name="close" :size="16" />
          </button>
        </div>

        <!-- Step 1: email -->
        <form v-if="forgotStep === 'email'" class="mt-6 flex flex-col gap-5" novalidate @submit.prevent="sendCode">
          <p class="text-sm text-back-prime/75">
            {{ t('auth.forgotModalDesc') }}
          </p>

          <FormField
            id="forgot-email"
            v-model="forgotEmail"
            tone="light"
            type="email"
            :label="t('auth.emailOnlyLabel')"
            :placeholder="t('auth.emailOnlyPlaceholder')"
            autocomplete="email"
          />

          <p
            v-if="forgotError"
            class="rounded-xl border border-red-400/40 bg-red-50 px-4 py-3 text-sm font-medium text-red-600"
            role="alert"
          >
            {{ forgotError }}
          </p>

          <BaseButton type="submit" variant="dark" size="lg" block class="!h-[54px]" :disabled="forgotLoading">
            {{ forgotLoading ? t('auth.sendingBtn') : t('auth.sendCodeBtn') }}
          </BaseButton>
        </form>

        <!-- Step 2: code and new password -->
        <form v-else class="mt-6 flex flex-col gap-5" novalidate @submit.prevent="resetPassword">
          <p
            v-if="forgotInfo"
            class="rounded-xl border border-back-prime/10 bg-back-prime/5 px-4 py-3 text-sm text-back-prime/80"
            role="status"
          >
            {{ forgotInfo }}
          </p>

          <FormField
            id="forgot-otp"
            v-model="otpCode"
            tone="light"
            :label="t('auth.otpSixLabel')"
            placeholder="123456"
            autocomplete="one-time-code"
          />

          <FormField
            id="forgot-new-password"
            v-model="newPassword"
            tone="light"
            type="password"
            :label="t('auth.newPasswordLabel')"
            :placeholder="t('auth.newPasswordPlaceholder')"
            autocomplete="new-password"
          />

          <p
            v-if="forgotError"
            class="rounded-xl border border-red-400/40 bg-red-50 px-4 py-3 text-sm font-medium text-red-600"
            role="alert"
          >
            {{ forgotError }}
          </p>

          <BaseButton type="submit" variant="dark" size="lg" block class="!h-[54px]" :disabled="forgotLoading">
            {{ forgotLoading ? t('common.saving') : t('auth.changePasswordBtn') }}
          </BaseButton>

          <div class="flex items-center justify-between text-[13px]">
            <button
              type="button"
              class="cursor-pointer font-semibold text-blue-600 hover:underline"
              @click="backToEmailStep"
            >
              {{ t('auth.useAnotherEmail') }}
            </button>
            <button
              type="button"
              class="cursor-pointer font-semibold text-blue-600 hover:underline disabled:opacity-50"
              :disabled="forgotLoading"
              @click="sendCode"
            >
              {{ t('auth.resendCodeBtn') }}
            </button>
          </div>
        </form>
      </div>
    </BaseModal>
  </AuthLayout>
</template>
