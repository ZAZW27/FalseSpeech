import { watch } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { t, useI18n } from '@/assets/js/i18n'
import LandingLayout from '@/components/layout/LandingLayout.vue'

const LandingPage = () => import('@/pages/landing/page.vue')
const DetailPage = () => import('@/pages/detail/page.vue')
const LoginPage = () => import('@/pages/login/page.vue')
const RegisterPage = () => import('@/pages/register/page.vue')
const DashboardPage = () => import('@/pages/dashboard/page.vue')
const HistoryPage = () => import('@/pages/history/page.vue')
const PlanPage = () => import('@/pages/plan/page.vue')
const ProfilePage = () => import('@/pages/profile/page.vue')
const PaymentFinishPage = () => import('@/pages/payment/finish.vue')
const VerifyReportPage = () => import('@/pages/verify/page.vue')

const routes = [
  {
    path: '/',
    component: LandingLayout,
    children: [
      { path: '', name: 'home', component: LandingPage, meta: { titleKey: 'nav.home', section: 'home' } },
      { path: 'about', name: 'about', component: LandingPage, meta: { titleKey: 'nav.about', section: 'about' } },
      {
        path: 'subscription',
        name: 'subscription',
        component: LandingPage,
        meta: { titleKey: 'nav.subscriptions', section: 'subscription' },
      },
      { path: 'contact', name: 'contact', component: LandingPage, meta: { titleKey: 'nav.contact', section: 'contact' } },
      { path: 'detail/:id', name: 'detail', component: DetailPage, meta: { titleKey: 'nav.subscription' } },
    ],
  },
  { path: '/login', name: 'login', component: LoginPage, meta: { titleKey: 'nav.login' } },
  { path: '/register', name: 'register', component: RegisterPage, meta: { titleKey: 'nav.register' } },
  { path: '/dashboard', name: 'dashboard', component: DashboardPage, meta: { titleKey: 'nav.dashboard' } },
  { path: '/history', name: 'history', component: HistoryPage, meta: { titleKey: 'nav.history' } },
  { path: '/plan', name: 'plan', component: PlanPage, meta: { titleKey: 'plan.title' } },
  { path: '/profile', name: 'profile', component: ProfilePage, meta: { titleKey: 'profile.title' } },
  { path: '/payment/finish', name: 'payment-finish', component: PaymentFinishPage, meta: { titleKey: 'paymentFinish.pageTitle' } },
  { path: '/verify/:token', name: 'verify-report', component: VerifyReportPage, meta: { titleKey: 'verify.badge' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, saved) {
    if (saved) return saved
    if (to.meta.section) {
      if (to.meta.section === 'home') return { top: 0, behavior: 'smooth' }
      return { el: `#${to.meta.section}`, behavior: 'smooth' }
    }
    return { top: 0 }
  },
})

const applyDocumentTitle = (route) => {
  if (typeof document === 'undefined') return
  const label = route?.meta?.titleKey ? t(route.meta.titleKey) : 'False Speech'
  document.title = `${label} | False Speech`
}

router.afterEach((to) => {
  applyDocumentTitle(to)
})

const { lang } = useI18n()
watch(lang, () => {
  applyDocumentTitle(router.currentRoute.value)
})

export default router
