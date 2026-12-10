import { computed, ref } from 'vue'
import { heroResults } from '@/assets/data/heroResults'

const ROTATE_MS = 4000

// Module-level state so any component can open the same listening session.
const isOpen = ref(false)
const index = ref(0)
let timer = null

export function useListeningSession() {
  const result = computed(() => heroResults.value[index.value])

  const start = () => {
    index.value = 0
    isOpen.value = true
    clearInterval(timer)
    timer = setInterval(() => {
      index.value = (index.value + 1) % heroResults.value.length
    }, ROTATE_MS)
  }

  const stop = () => {
    isOpen.value = false
    clearInterval(timer)
    timer = null
  }

  return { isOpen, result, start, stop }
}
