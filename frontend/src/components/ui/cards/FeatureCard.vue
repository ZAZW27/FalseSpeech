<script setup>
defineProps({
  number: { type: String, required: true },
  title: { type: String, required: true },
  description: { type: String, required: true },
})
</script>

<template>
  <article
    class="group -mt-px border-y border-white/20 p-8 transition-all duration-300 hover:bg-white/[0.06] hover:backdrop-blur-lg lg:border-l lg:[&:nth-child(3n+1)]:border-l-0"
  >
    <span
      class="flex size-12 items-center justify-start rounded-xl text-4xl font-extrabold text-brand-green transition-transform duration-200 group-hover:translate-x-1"
    >
      {{ number }}
    </span>
    <h3 class="mt-8 text-2xl font-extrabold text-white">{{ title }}</h3>
    <p class="mt-5 text-[15px] leading-relaxed text-slate-200">
      {{ description }}
    </p>
  </article>
</template>
