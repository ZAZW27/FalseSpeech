<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from '@/assets/js/i18n'

const STORAGE_KEY = 'fs_dashboard_tutorial_seen_v1'
const { t } = useI18n()

const STEP_DEFS = [
  { id: 'welcome', key: 'welcome', target: null },
  { id: 'source-toggle', key: 'sourceToggle', target: '[data-tour="source-toggle"]' },
  { id: 'play-control', key: 'playControl', target: '[data-tour="play-control"]' },
  { id: 'auto-detect', key: 'autoDetect', target: '[data-tour="auto-detect"]' },
  { id: 'capture-controls', key: 'captureControls', target: '[data-tour="capture-controls"]' },
  { id: 'verdict-panel', key: 'verdictPanel', target: '[data-tour="verdict-panel"]' },
  { id: 'alerts-toggle', key: 'alertsToggle', target: '[data-tour="alerts-toggle"]' },
  { id: 'terminal-toggle', key: 'terminalToggle', target: '[data-tour="terminal-toggle"]' },
  { id: 'stats-row', key: 'statsRow', target: '[data-tour="stats-row"]' },
]

const isOpen = ref(false)
const stepIndex = ref(0)
const activeStepDefs = ref([])
const spotlightRect = ref(null)
const viewport = ref({ width: 1280, height: 800 })

const currentStep = computed(() => {
  const def = activeStepDefs.value[stepIndex.value]
  if (!def) return null
  return {
    ...def,
    title: t(`dashboard.tutorial.steps.${def.key}.title`),
    body: t(`dashboard.tutorial.steps.${def.key}.body`),
  }
})
const isFirst = computed(() => stepIndex.value === 0)
const isLast = computed(() => stepIndex.value >= activeStepDefs.value.length - 1)

const updateViewport = () => {
  if (typeof window === 'undefined') return
  const vw = document.documentElement?.clientWidth || window.innerWidth
  const vh = document.documentElement?.clientHeight || window.innerHeight
  viewport.value = { width: vw, height: vh }
}

const buildAvailableSteps = () => {
  if (typeof document === 'undefined') return STEP_DEFS
  return STEP_DEFS.filter((step) => !step.target || Boolean(document.querySelector(step.target)))
}

const measureCurrentTarget = async (scroll = false) => {
  updateViewport()
  const step = currentStep.value
  if (!step || !step.target) {
    spotlightRect.value = null
    return
  }

  const el = document.querySelector(step.target)
  if (!el) {
    spotlightRect.value = null
    return
  }

  if (scroll) {
    el.scrollIntoView({ behavior: 'smooth', block: 'center', inline: 'nearest' })
    await new Promise((r) => setTimeout(r, 320))
  }

  const r = el.getBoundingClientRect()
  const pad = 8
  spotlightRect.value = {
    top: Math.max(8, r.top - pad),
    left: Math.max(8, r.left - pad),
    width: Math.min(viewport.value.width - 16, r.width + pad * 2),
    height: r.height + pad * 2,
  }
}

const spotlightStyle = computed(() => {
  const r = spotlightRect.value
  if (!r) return null
  return {
    top: `${r.top}px`,
    left: `${r.left}px`,
    width: `${r.width}px`,
    height: `${r.height}px`,
  }
})

const tooltipStyle = computed(() => {
  const vw = viewport.value.width
  const vh = viewport.value.height
  const cardWidth = Math.min(410, vw - 32)
  const r = spotlightRect.value

  if (!r) {
    return {
      width: `${cardWidth}px`,
      top: '50%',
      left: '50%',
      transform: 'translate(-50%, -50%)',
    }
  }

  const gap = 16
  const estHeight = 265
  const spaceBelow = vh - (r.top + r.height)
  const placeAbove = spaceBelow < estHeight && r.top > estHeight

  let top = placeAbove ? r.top - estHeight - gap : r.top + r.height + gap
  top = Math.max(16, Math.min(vh - estHeight - 16, top))

  let left = r.left + r.width / 2 - cardWidth / 2
  left = Math.max(16, Math.min(vw - cardWidth - 16, left))

  return {
    width: `${cardWidth}px`,
    top: `${top}px`,
    left: `${left}px`,
  }
})

const markSeen = () => {
  try {
    localStorage.setItem(STORAGE_KEY, 'true')
  } catch {}
}

const startTutorial = async () => {
  activeStepDefs.value = buildAvailableSteps()
  if (!activeStepDefs.value.length) return
  stepIndex.value = 0
  isOpen.value = true
  await nextTick()
  await measureCurrentTarget(true)
}

const finishTutorial = () => {
  markSeen()
  isOpen.value = false
  spotlightRect.value = null
}

const nextStep = async () => {
  if (isLast.value) {
    finishTutorial()
    return
  }
  stepIndex.value += 1
  await nextTick()
  await measureCurrentTarget(true)
}

const prevStep = async () => {
  if (isFirst.value) return
  stepIndex.value -= 1
  await nextTick()
  await measureCurrentTarget(true)
}

const onKeydown = (e) => {
  if (!isOpen.value) return
  if (e.key === 'Escape') finishTutorial()
  else if (e.key === 'ArrowRight' || e.key === 'Enter') nextStep()
  else if (e.key === 'ArrowLeft') prevStep()
}

const onWindowChange = () => {
  if (isOpen.value) measureCurrentTarget(false)
}

let autoTimer = null

onMounted(() => {
  updateViewport()
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('resize', onWindowChange)
  window.addEventListener('scroll', onWindowChange, { passive: true })

  let seen = false
  try {
    seen = localStorage.getItem(STORAGE_KEY) === 'true'
  } catch {}

  if (!seen) {
    autoTimer = setTimeout(() => {
      startTutorial()
    }, 550)
  }
})

onBeforeUnmount(() => {
  if (autoTimer) clearTimeout(autoTimer)
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('resize', onWindowChange)
  window.removeEventListener('scroll', onWindowChange)
})
</script>

<template>
  <!-- Fixed bottom-right floating replay button -->
  <button
    type="button"
    class="fixed bottom-6 right-6 z-40 inline-flex cursor-pointer items-center gap-2 rounded-full border border-brand-green/50 bg-back-prime px-4 py-2.5 text-xs font-extrabold text-white shadow-[0_12px_32px_rgba(0,0,0,0.5)] transition-all duration-200 hover:-translate-y-0.5 hover:border-brand-green hover:bg-back-secondary hover:text-secondary hover:shadow-[0_16px_38px_rgba(183,216,148,0.24)]"
    :aria-label="t('dashboard.tutorial.openAria')"
    @click="startTutorial"
  >
    <span
      class="flex size-5 items-center justify-center rounded-full bg-brand-green/25 text-[11px] font-extrabold text-brand-green"
      aria-hidden="true"
    >
      ?
    </span>
    <span>{{ t('dashboard.tutorial.button') }}</span>
  </button>

  <!-- Interactive Spotlight Tutorial Overlay -->
  <Teleport to="body">
    <Transition name="modal-fade">
      <div
        v-if="isOpen && currentStep"
        class="fixed inset-0 z-[70]"
        role="dialog"
        aria-modal="true"
        :aria-label="currentStep.title"
      >
        <div
          v-if="!spotlightStyle"
          class="absolute inset-0 bg-black/75 backdrop-blur-[2px]"
          @click="finishTutorial"
        />

        <div
          v-else
          class="pointer-events-none fixed rounded-2xl border-2 border-brand-green transition-all duration-300 ease-out"
          :style="{
            ...spotlightStyle,
            boxShadow: '0 0 0 9999px rgba(10, 14, 22, 0.78), 0 0 32px rgba(183, 216, 148, 0.35)',
          }"
        />

        <div v-if="spotlightStyle" class="absolute inset-0" @click="finishTutorial" />

        <!-- Floating Step Card -->
        <div
          class="fixed z-10 rounded-2xl border border-brand-green/45 bg-gradient-to-b from-[#293245] to-back-prime p-5 text-white shadow-[0_24px_64px_rgba(0,0,0,0.72)] transition-all duration-300 ease-out"
          :style="tooltipStyle"
          @click.stop
        >
          <div class="flex items-center justify-between gap-3">
            <span class="rounded-full border border-brand-green/40 bg-brand-green/15 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-secondary">
              {{
                t('dashboard.tutorial.stepOf', {
                  current: stepIndex + 1,
                  total: activeStepDefs.length,
                })
              }}
            </span>
            <button
              type="button"
              class="cursor-pointer rounded-lg px-2 py-0.5 text-xs font-bold text-slate-200 transition hover:bg-white/10 hover:text-white"
              @click="finishTutorial"
            >
              {{ t('common.skip') }}
            </button>
          </div>

          <!-- Progress segments -->
          <div class="mt-3 flex gap-1.5" aria-hidden="true">
            <span
              v-for="(s, idx) in activeStepDefs"
              :key="s.id"
              :class="[
                'h-1.5 flex-1 rounded-full transition-colors duration-300',
                idx <= stepIndex ? 'bg-brand-green' : 'bg-white/15',
              ]"
            />
          </div>

          <h3 class="mt-4 text-base font-extrabold text-white">{{ currentStep.title }}</h3>
          <p class="mt-2 text-xs font-medium leading-relaxed text-slate-100">{{ currentStep.body }}</p>
          <p class="mt-3 text-[11px] text-slate-300">{{ t('dashboard.tutorial.kbdHint') }}</p>

          <div class="mt-4 flex items-center justify-between gap-2">
            <button
              type="button"
              :disabled="isFirst"
              class="cursor-pointer rounded-xl border border-white/25 bg-white/[0.06] px-3.5 py-2 text-xs font-bold text-slate-100 transition hover:-translate-y-0.5 hover:border-white/45 hover:bg-white/15 disabled:pointer-events-none disabled:opacity-35"
              @click="prevStep"
            >
              {{ t('common.back') }}
            </button>

            <button
              type="button"
              class="cursor-pointer rounded-xl bg-gradient-to-r from-[#E0F8C7] via-[#c5e5a2] to-[#B7D894] px-4 py-2 text-xs font-extrabold text-back-prime shadow-[0_6px_18px_rgba(183,216,148,0.28)] transition hover:-translate-y-0.5 hover:brightness-108 hover:shadow-[0_10px_24px_rgba(183,216,148,0.45)]"
              @click="nextStep"
            >
              {{ isLast ? t('common.finish') : t('common.next') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
