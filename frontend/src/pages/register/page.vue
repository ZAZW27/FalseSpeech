<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { API_BASE } from '@/assets/js/api'
import { useI18n } from '@/assets/js/i18n'
import AuthLayout from '@/components/layout/AuthLayout.vue'
import BrandPanel from '@/pages/login/BrandPanel.vue'
import FormField from '@/components/ui/inputs/FormField.vue'
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import LanguageToggle from '@/components/ui/buttons/LanguageToggle.vue'
import Icon from '@/components/ui/icons/Icon.vue'

const SEND_OTP_URL = `${API_BASE}/api/auth/register/send-otp`
const VERIFY_OTP_URL = `${API_BASE}/api/auth/register/verify-otp`
const REDIRECT_DELAY_MS = 1500

const router = useRouter()
const { t } = useI18n()

const name = ref('')
const email = ref('')
const phone = ref('')
const password = ref('')
const confirmPassword = ref('')

const otpCode = ref('')
const isOtpSent = ref(false)

const isLoading = ref(false)
const isResending = ref(false)
const resendCooldown = ref(0)
const otpExpiresIn = ref(0)
const errorMessage = ref('')
const successMessage = ref('')

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
let redirectTimer = null
let cooldownTimer = null
let expiryTimer = null

const confirmMismatchError = computed(() =>
  confirmPassword.value.length > 0 && password.value !== confirmPassword.value
    ? t('auth.pwMismatch')
    : '',
)
const passwordsMatch = computed(
  () =>
    password.value.length >= 8 &&
    confirmPassword.value.length > 0 &&
    password.value === confirmPassword.value,
)

const formattedOtpExpiry = computed(() => {
  const mins = Math.floor(otpExpiresIn.value / 60)
  const secs = otpExpiresIn.value % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
})

const startOtpExpiryTimer = (seconds = 300) => {
  clearInterval(expiryTimer)
  otpExpiresIn.value = seconds
  expiryTimer = setInterval(() => {
    if (otpExpiresIn.value <= 1) {
      clearInterval(expiryTimer)
      otpExpiresIn.value = 0
    } else {
      otpExpiresIn.value -= 1
    }
  }, 1000)
}

const startResendCooldown = (seconds = 60) => {
  clearInterval(cooldownTimer)
  resendCooldown.value = seconds
  cooldownTimer = setInterval(() => {
    if (resendCooldown.value <= 1) {
      clearInterval(cooldownTimer)
      resendCooldown.value = 0
    } else {
      resendCooldown.value -= 1
    }
  }, 1000)
}

const handleOtpInput = (e) => {
  const cleanValue = e.target.value.replace(/[^0-9]/g, '')
  otpCode.value = cleanValue.slice(0, 6)
}

const readError = (data, status) => {
  if (status === 404) return t('auth.errConnNotFound')
  if (typeof data?.detail === 'string') return data.detail
  if (Array.isArray(data?.detail)) {
    const messages = data.detail.map((item) => item?.msg).filter(Boolean)
    if (messages.length) return messages.join('. ')
  }
  return t('auth.errSomethingWrong')
}

const submitRegistration = async () => {
  if (isLoading.value) return
  errorMessage.value = ''

  if (
    !name.value.trim() ||
    !email.value.trim() ||
    !phone.value.trim() ||
    !password.value ||
    !confirmPassword.value
  ) {
    errorMessage.value = t('auth.errFillAll')
    return
  }
  if (!emailPattern.test(email.value.trim())) {
    errorMessage.value = t('auth.errInvalidEmail')
    return
  }
  if (password.value.length < 8) {
    errorMessage.value = t('auth.pwMinLength')
    return
  }
  if (password.value !== confirmPassword.value) {
    errorMessage.value = t('auth.pwMismatch')
    return
  }

  isLoading.value = true

  try {
    const response = await fetch(SEND_OTP_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: name.value.trim(),
        email: email.value.trim(),
        phone: phone.value.trim(),
        password: password.value,
      }),
    })

    const data = await response.json().catch(() => null)

    if (!response.ok) {
      errorMessage.value = readError(data, response.status)
      return
    }

    isOtpSent.value = true
    startResendCooldown(60)
    startOtpExpiryTimer(300)
    successMessage.value = t('auth.otpSentSuccess')
  } catch {
    errorMessage.value = t('auth.errServerUnreachable')
  } finally {
    isLoading.value = false
  }
}

const resendOtp = async () => {
  if (isResending.value || resendCooldown.value > 0) return
  errorMessage.value = ''
  successMessage.value = ''
  isResending.value = true

  try {
    const response = await fetch(SEND_OTP_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: name.value.trim(),
        email: email.value.trim(),
        phone: phone.value.trim(),
        password: password.value,
      }),
    })

    const data = await response.json().catch(() => null)

    if (!response.ok) {
      errorMessage.value = readError(data, response.status)
      return
    }

    otpCode.value = ''
    startResendCooldown(60)
    startOtpExpiryTimer(300)
    successMessage.value = data?.message || t('auth.otpResentSuccess')
  } catch {
    errorMessage.value = t('auth.errServerUnreachable')
  } finally {
    isResending.value = false
  }
}

const submitOtp = async () => {
  if (isLoading.value) return
  errorMessage.value = ''

  if (!otpCode.value || otpCode.value.length !== 6) {
    errorMessage.value = t('auth.errOtpMustBeSix')
    return
  }

  isLoading.value = true
  successMessage.value = ''

  try {
    const response = await fetch(VERIFY_OTP_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.value.trim(),
        otp_code: otpCode.value.trim(),
      }),
    })

    const data = await response.json().catch(() => null)

    if (!response.ok) {
      errorMessage.value = readError(data, response.status)
      return
    }

    successMessage.value = t('auth.regSuccessRedirect')
    redirectTimer = setTimeout(() => router.push('/login'), REDIRECT_DELAY_MS)
  } catch {
    errorMessage.value = t('auth.errServerUnreachable')
  } finally {
    isLoading.value = false
  }
}

onBeforeUnmount(() => {
  clearTimeout(redirectTimer)
  clearInterval(cooldownTimer)
  clearInterval(expiryTimer)
})
</script>

<template>
  <AuthLayout>
    <template #brand>
      <BrandPanel :title="t('auth.regBrandTitle')" :subtitle="t('auth.regBrandSub')" />
    </template>

    <div
      class="rounded-[28px] border border-back-prime/10 bg-white p-6 shadow-[0_20px_60px_rgba(7,20,51,0.08)] sm:p-[45px]"
    >
      <div class="flex items-center justify-between gap-3">
        <p class="text-xs font-bold uppercase tracking-[0.2em] text-[#2f6b5e]">
          {{ isOtpSent ? t('auth.verificationEyebrow') : t('auth.getStartedEyebrow') }}
        </p>
        <LanguageToggle tone="light" compact />
      </div>

      <h1 class="mt-2.5 text-[28px] font-extrabold leading-tight text-back-prime sm:text-[32px]">
        {{ isOtpSent ? t('auth.otpTitle') : t('auth.regTitle') }}
      </h1>
      <p class="mt-3 text-sm text-back-prime/75">
        {{
          isOtpSent
            ? t('auth.otpSubtitle', { email })
            : t('auth.regSubtitle')
        }}
      </p>

      <!-- STAGE 1: REGISTRATION FORM WITH CONFIRM PASSWORD -->
      <form
        v-if="!isOtpSent"
        class="mt-7 flex flex-col gap-4"
        novalidate
        @submit.prevent="submitRegistration"
      >
        <FormField
          id="register-name"
          v-model="name"
          tone="light"
          :label="t('auth.fullNameLabel')"
          :placeholder="t('auth.fullNamePlaceholder')"
          autocomplete="name"
        />
        <FormField
          id="register-email"
          v-model="email"
          tone="light"
          type="email"
          :label="t('auth.emailOnlyLabel')"
          :placeholder="t('auth.emailOnlyPlaceholder')"
          autocomplete="email"
        />
        <FormField
          id="register-phone"
          v-model="phone"
          tone="light"
          type="tel"
          :label="t('auth.phoneLabel')"
          :placeholder="t('auth.phonePlaceholder')"
          autocomplete="tel"
        />
        <FormField
          id="register-password"
          v-model="password"
          tone="light"
          type="password"
          :label="t('auth.passwordLabel')"
          :placeholder="t('auth.createPwPlaceholder')"
          autocomplete="new-password"
        />
        <div>
          <FormField
            id="register-confirm-password"
            v-model="confirmPassword"
            tone="light"
            type="password"
            :label="t('auth.confirmPasswordLabel')"
            :placeholder="t('auth.confirmPasswordPlaceholder')"
            autocomplete="new-password"
            :error="confirmMismatchError"
          />
          <p
            v-if="passwordsMatch"
            class="mt-1.5 flex items-center gap-1.5 text-xs font-semibold text-[#2f6b5e]"
          >
            <Icon name="check" :size="12" />
            <span>{{ t('auth.pwMatch') }}</span>
          </p>
        </div>

        <p
          v-if="errorMessage"
          class="rounded-xl border border-red-400/40 bg-red-50 px-4 py-3 text-sm font-medium text-red-600"
          role="alert"
        >
          {{ errorMessage }}
        </p>

        <BaseButton
          type="submit"
          variant="dark"
          size="lg"
          block
          class="mt-1 !h-[54px]"
          :disabled="isLoading || Boolean(confirmMismatchError)"
        >
          {{ isLoading ? t('auth.processingBtn') : t('auth.createAccountBtn') }}
        </BaseButton>
      </form>

      <!-- STAGE 2: OTP VERIFICATION -->
      <form v-else class="mt-8 flex flex-col gap-5" novalidate @submit.prevent="submitOtp">
        <div class="flex flex-col gap-2">
          <div class="flex items-center justify-between gap-2">
            <label for="register-otp" class="text-sm font-semibold text-back-prime">
              {{ t('auth.otpCodeLabel') }}
            </label>
            <span
              :class="[
                'rounded-full px-2.5 py-0.5 text-xs font-semibold tabular-nums',
                otpExpiresIn === 0
                  ? 'bg-red-100 text-red-600'
                  : otpExpiresIn <= 60
                    ? 'bg-amber-100 text-amber-700'
                    : 'bg-slate-100 text-slate-600',
              ]"
            >
              {{
                otpExpiresIn > 0
                  ? t('auth.expiresIn', { time: formattedOtpExpiry })
                  : t('auth.otpExpired')
              }}
            </span>
          </div>
          <input
            id="register-otp"
            :value="otpCode"
            type="text"
            inputmode="numeric"
            placeholder="123456"
            maxlength="6"
            class="rounded-xl border border-back-prime/20 bg-white px-4 py-3 text-base text-back-prime focus:border-brand-green focus:outline-none focus:ring-2 focus:ring-brand-green/20"
            @input="handleOtpInput"
          />
          <p v-if="otpExpiresIn === 0" class="text-xs font-medium text-red-500">
            {{ t('auth.otpExpiredHint') }}
          </p>
        </div>

        <p
          v-if="errorMessage"
          class="rounded-xl border border-red-400/40 bg-red-50 px-4 py-3 text-sm font-medium text-red-600"
          role="alert"
        >
          {{ errorMessage }}
        </p>
        <p
          v-if="successMessage"
          class="rounded-xl border border-brand-green/50 bg-brand-green/15 px-4 py-3 text-sm font-medium text-back-prime"
          role="status"
        >
          {{ successMessage }}
        </p>

        <BaseButton
          type="submit"
          variant="dark"
          size="lg"
          block
          class="!h-[54px]"
          :disabled="isLoading || otpCode.length !== 6 || otpExpiresIn === 0"
        >
          {{ isLoading ? t('auth.verifyingBtn') : t('auth.verifyOtpBtn') }}
        </BaseButton>

        <div class="mt-1 flex items-center justify-between gap-3 text-sm">
          <button
            type="button"
            class="cursor-pointer font-semibold text-blue-600 transition hover:underline disabled:cursor-not-allowed disabled:text-gray-400 disabled:no-underline"
            :disabled="isResending || resendCooldown > 0"
            @click="resendOtp"
          >
            {{
              isResending
                ? t('auth.resendingOtpBtn')
                : resendCooldown > 0
                  ? t('auth.resendOtpCooldown', { sec: resendCooldown })
                  : t('auth.resendOtpBtn')
            }}
          </button>

          <button
            type="button"
            class="cursor-pointer font-medium text-gray-600 transition hover:text-back-prime"
            @click="
              isOtpSent = false;
              errorMessage = '';
              successMessage = '';
              otpCode = '';
              resendCooldown = 0;
            "
          >
            {{ t('auth.wrongEmailBack') }}
          </button>
        </div>
      </form>

      <p v-if="!isOtpSent" class="mt-6 text-center text-sm text-back-prime/75">
        {{ t('auth.alreadyHaveAccount') }}
        <RouterLink to="/login" class="font-bold text-blue-600 transition hover:text-blue-700 hover:underline">
          {{ t('auth.loginHere') }}
        </RouterLink>
      </p>

      <p class="mt-6 flex items-center justify-center gap-2 text-center text-[13px] text-back-prime/65">
        <span class="text-[#2f6b5e]"><Icon name="shield" :size="16" /></span>
        {{ t('common.privacyNote') }}
      </p>
    </div>
  </AuthLayout>
</template>
