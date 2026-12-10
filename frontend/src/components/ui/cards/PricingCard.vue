<script setup>
import BaseButton from '@/components/ui/buttons/BaseButton.vue'
import PlanTag from '@/components/ui/badges/PlanTag.vue'
import Icon from '@/components/ui/icons/Icon.vue'

defineProps({
  plan: { type: Object, required: true },
  dark: { type: Boolean, default: true },
})
</script>

<template>
  <article
    :class="[
      'plan-card relative flex flex-col rounded-3xl border p-7 sm:p-8',
      'transition-all duration-300 ease-out',
      'hover:z-20 hover:-translate-y-1.5 hover:shadow-[0_24px_56px_rgba(0,0,0,0.42)]',
      'lg:min-h-[580px]',
      plan.featured
        ? 'border-brand-green/55 bg-gradient-to-br from-back-prime via-back-secondary to-[#2f6b5e] text-white shadow-[0_16px_44px_rgba(47,107,94,0.28)]'
        : dark
          ? 'border-white/15 bg-back-secondary/55 text-white hover:border-brand-green/40'
          : 'border-zinc-300 bg-white text-back-prime',
    ]"
  >
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h3 class="text-2xl font-extrabold">{{ plan.name }}</h3>
      <PlanTag v-if="plan.tag" :label="plan.tag" />
    </div>

    <p
      v-if="plan.summary"
      :class="[
        'mt-2 text-xs leading-relaxed',
        plan.featured || dark ? 'text-slate-200' : 'text-back-prime/70',
      ]"
    >
      {{ plan.summary }}
    </p>

    <div class="mt-6 @container">
      <p class="whitespace-nowrap font-extrabold leading-tight text-[length:clamp(1.75rem,14cqw,2.75rem)]">
        {{ plan.price }}
      </p>
      <p
        :class="[
          'mt-1 text-sm font-medium',
          plan.featured || dark ? 'text-slate-200' : 'text-back-prime/70',
        ]"
      >
        {{ plan.period }}
      </p>
    </div>

    <hr
      :class="[
        'my-7 border-t',
        plan.featured || dark ? 'border-white/15' : 'border-back-prime/10',
      ]"
    />

    <ul class="flex flex-1 flex-col gap-3.5">
      <li
        v-for="feature in plan.features"
        :key="feature"
        :class="[
          'flex items-center gap-3 text-[15px]',
          plan.featured || dark ? 'text-slate-100' : 'text-back-prime',
        ]"
      >
        <span
          :class="[
            'flex size-[22px] shrink-0 items-center justify-center rounded-full',
            plan.featured || dark
              ? 'bg-brand-green/25 text-brand-green'
              : 'bg-back-prime/10 text-back-prime',
          ]"
        >
          <Icon name="check" :size="14" />
        </span>
        <span>{{ feature }}</span>
      </li>
    </ul>

    <!-- Default CTA opens /detail/:id. Pages can replace it with the "cta" slot. -->
    <slot name="cta">
      <BaseButton
        :to="{ name: 'detail', params: { id: plan.id } }"
        :variant="plan.cta.variant"
        size="lg"
        block
        class="mt-8"
      >
        {{ plan.cta.label }}
      </BaseButton>
    </slot>
  </article>
</template>

<style>
@property --border-angle {
  syntax: '<angle>';
  inherits: false;
  initial-value: 0deg;
}

.plan-card::after {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: inherit;
  padding: 2px;
  pointer-events: none;
  background: conic-gradient(
    from var(--border-angle),
    transparent 0%,
    transparent 55%,
    #b7d894 80%,
    #ecfccb 100%
  );
  -webkit-mask:
    linear-gradient(#000 0 0) content-box,
    linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask-composite: exclude;
  opacity: 0;
  transition: opacity 0.3s ease;
  animation: plan-border-spin 2.4s linear infinite;
}

.plan-card:hover::after {
  opacity: 1;
}

@keyframes plan-border-spin {
  to {
    --border-angle: 360deg;
  }
}
</style>
