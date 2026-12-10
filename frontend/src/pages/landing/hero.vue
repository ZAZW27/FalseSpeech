<script setup>
import {useRouter} from "vue-router";
import {hero} from "@/assets/data/hero";
import {heroResults} from "@/assets/data/heroResults";
import LiveBadge from "@/components/ui/badges/LiveBadge.vue";
import PlayButton from "@/components/ui/buttons/PlayButton.vue";
import AnalysisCard from "@/components/ui/cards/AnalysisCard.vue";
import WaveformBars from "@/components/ui/charts/WaveformBars.vue";

const router = useRouter();

// The dashboard guards itself: without a token AppLayout redirects to /login.
// When logged in, autostart=1 tells the dashboard to start the listening session immediately.
const goToDashboard = () => router.push({path: "/dashboard", query: {autostart: "1"}});

// Desktop placement for each result card (data-driven, index matches heroResults).
const cardPositions = [
    "lg:absolute lg:right-12 lg:top-[136px] lg:w-[320px] xl:right-[25px]",
    "lg:absolute lg:right-[274px] lg:top-[620px] lg:w-[332px] xl:right-[274px]",
];
</script>

<template>
    <section
        id="home"
        class="snap-start relative flex min-h-[100svh] flex-col justify-center lg:pt-20 isolate overflow-hidden bg-gradient-to-br from-[#16181c] via-[#1d2739] to-[#36415A]"
    >
        <span
            class="pointer-events-none absolute md:-left-67 md:-top-67 -left-40 -top-40 -z-10 size-[320px] rounded-full bg-[#2f394a87] blur-[120px] lg:size-[620px]"
        />
        <span
            class="pointer-events-none absolute -bottom-[30svh] -right-[20svw] -z-10 size-[350px] rounded-full bg-[#525d7677] blur-[150px] lg:size-[640px]"
        />
        <span
            class="pointer-events-none opacity-70 absolute right-0 lg:top-32 top-[40%] -z-10 select-none lg:text-[200px] text-[14rem] font-extrabold uppercase leading-[0.85] tracking-tighter text-white/[0.04] lg:text-[300px] xl:text-[360px]"
            aria-hidden="true"
        >
            False<br />Speech
        </span>

        <div
            class="relative mx-auto flex w-full max-w-480 flex-col px-6 py-24 lg:px-12 lg:py-28 xl:px-20"
        >
            <div class="max-w-[660px]">
                <LiveBadge :label="hero.badge" />

                <h1
                    class="mt-7 text-balance text-4xl font-extrabold leading-[1.08] tracking-tight md:text-6xl xl:text-[68px]"
                >
                    {{ hero.headlineLead
                    }}<span
                        class="bg-linear-to-br from-brand-green to-secondary bg-clip-text text-transparent"
                        >{{ hero.headlineHighlight }}</span
                    >
                </h1>

                <p
                    class="mt-7 max-w-[540px] text-base leading-relaxed text-slate-200 md:text-lg"
                >
                    {{ hero.subtext }}
                </p>

                <div class="mt-10 flex items-center gap-5">
                    <PlayButton :label="hero.cta.label" @click="goToDashboard" />
                    <div>
                        <p class="text-xl font-extrabold text-white md:text-2xl">
                            {{ hero.cta.label }}
                        </p>
                        <p class="mt-1.5 text-sm font-medium text-slate-200">
                            {{ hero.cta.caption }}
                        </p>
                    </div>
                </div>
            </div>

            <!-- Waveform -->
            <div
                class="mt-12 h-[118px] w-full max-w-[520px] md:h-[160px] md:max-w-[520px] lg:absolute lg:right-0 lg:top-[340px] lg:mt-0 lg:h-[235px] lg:w-[620px] lg:max-w-none xl:w-[696px]"
            >
                <WaveformBars
                    :count="44"
                    glow
                    wobbles
                    bar-width-class="w-1.5 lg:w-2"
                    bar-class="bg-gradient-to-b from-secondary to-brand-green"
                />
            </div>

            <!-- Analysis cards -->
            <div
                class="mt-8 flex flex-col gap-5 md:flex-row md:flex-wrap lg:mt-0 lg:block"
            >
                <AnalysisCard
                    v-for="(result, i) in heroResults"
                    :key="result.id"
                    :result="result"
                    :class="['md:flex-1 lg:flex-none', cardPositions[i]]"
                />
            </div>
        </div>
    </section>
</template>
