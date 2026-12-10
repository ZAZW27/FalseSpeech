import { computed, ref } from 'vue'
import en from '@/assets/data/locales/en'
import id from '@/assets/data/locales/id'

const LANG_STORAGE_KEY = 'fs_lang'
const DICTIONARIES = { en, id }

const readInitialLang = () => {
  try {
    const saved = localStorage.getItem(LANG_STORAGE_KEY)
    if (saved === 'id' || saved === 'en') return saved
  } catch {
    // Ignore storage read errors in restricted browsing modes
  }
  return 'en'
}

const lang = ref(readInitialLang())

if (typeof document !== 'undefined') {
  document.documentElement.lang = lang.value
}

export const setLang = (next) => {
  const normalized = next === 'id' ? 'id' : 'en'
  lang.value = normalized
  if (typeof document !== 'undefined') {
    document.documentElement.lang = normalized
  }
  try {
    localStorage.setItem(LANG_STORAGE_KEY, normalized)
  } catch {
    // Ignore storage quota errors
  }
}

export const toggleLang = () => {
  setLang(lang.value === 'en' ? 'id' : 'en')
}

const resolvePath = (obj, path) => {
  if (!obj || !path) return undefined
  return path.split('.').reduce((acc, part) => (acc != null ? acc[part] : undefined), obj)
}

export const t = (key, params = {}) => {
  const currentDict = DICTIONARIES[lang.value] || en
  let raw = resolvePath(currentDict, key)
  if (raw === undefined) raw = resolvePath(en, key)
  if (raw === undefined) return key
  if (typeof raw !== 'string') return raw

  return raw.replace(/\{(\w+)\}/g, (_, token) =>
    params[token] !== undefined && params[token] !== null ? String(params[token]) : `{${token}}`,
  )
}

export const getLocaleTag = () => (lang.value === 'id' ? 'id-ID' : 'en-US')

export function useI18n() {
  return {
    lang,
    isIndonesian: computed(() => lang.value === 'id'),
    setLang,
    toggleLang,
    t,
    localeTag: computed(() => (lang.value === 'id' ? 'id-ID' : 'en-US')),
  }
}
