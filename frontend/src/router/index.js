import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/store/user'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/403',
    name: 'forbidden',
    component: () => import('@/views/ForbiddenView.vue'),
    meta: { public: true, title: '无访问权限' },
  },
  {
    path: '/',
    component: () => import('@/layout/AppLayout.vue'),
    children: [
      { path: '', redirect: '/login' },
      {
        path: 'analytics',
        name: 'analytics',
        component: () => import('@/views/AnalyticsView.vue'),
        meta: { roles: ['student', 'enterprise', 'admin'], title: '数据大屏' },
      },
      {
        path: 'analytics/alumni',
        name: 'alumni-analytics',
        component: () => import('@/views/AlumniAnalyticsView.vue'),
        meta: { roles: ['student', 'enterprise', 'admin'], title: '往届就业分析' },
      },
      {
        path: 'analytics/algorithm',
        name: 'data-mining',
        component: () => import('@/views/DataMiningView.vue'),
        meta: { roles: ['student', 'enterprise', 'admin'], title: '数据挖掘算法演示' },
      },
      {
        path: 'student/home',
        name: 'student-home',
        component: () => import('@/views/StudentHome.vue'),
        meta: { roles: ['student'], title: '学生首页' },
      },
      {
        path: 'jobs',
        name: 'job-list',
        component: () => import('@/views/JobListView.vue'),
        meta: { roles: ['student'], title: '岗位浏览' },
      },
      {
        path: 'jobs/:id',
        name: 'job-detail',
        component: () => import('@/views/JobDetailView.vue'),
        meta: { roles: ['student'], title: '岗位详情' },
      },
      {
        path: 'student/profile',
        name: 'student-profile',
        component: () => import('@/views/StudentProfileView.vue'),
        meta: { roles: ['student'], title: '简历与求职意向' },
      },
      {
        path: 'student/favorites',
        name: 'student-favorites',
        component: () => import('@/views/FavoriteListView.vue'),
        meta: { roles: ['student'], title: '我的收藏' },
      },
      {
        path: 'student/applications',
        name: 'student-applications',
        component: () => import('@/views/ApplicationListView.vue'),
        meta: { roles: ['student'], title: '我的投递' },
      },
      {
        path: 'student/jobs',
        redirect: '/jobs',
      },
      {
        path: 'enterprise/home',
        name: 'enterprise-home',
        component: () => import('@/views/EnterpriseHome.vue'),
        meta: { roles: ['enterprise'], title: '企业首页' },
      },
      {
        path: 'enterprise/profile',
        name: 'enterprise-profile',
        component: () => import('@/views/EnterpriseProfileView.vue'),
        meta: { roles: ['enterprise'], title: '企业资料' },
      },
      {
        path: 'enterprise/jobs',
        name: 'enterprise-jobs',
        component: () => import('@/views/EnterpriseJobListView.vue'),
        meta: { roles: ['enterprise'], title: '岗位管理' },
      },
      {
        path: 'enterprise/jobs/new',
        name: 'enterprise-job-new',
        component: () => import('@/views/EnterpriseJobEditView.vue'),
        meta: { roles: ['enterprise'], title: '发布岗位' },
      },
      {
        path: 'enterprise/jobs/:id/edit',
        name: 'enterprise-job-edit',
        component: () => import('@/views/EnterpriseJobEditView.vue'),
        meta: { roles: ['enterprise'], title: '编辑岗位' },
      },
      {
        path: 'enterprise/applications',
        name: 'enterprise-applications',
        component: () => import('@/views/EnterpriseApplicationView.vue'),
        meta: { roles: ['enterprise'], title: '投递处理' },
      },
      {
        path: 'admin/home',
        name: 'admin-home',
        component: () => import('@/views/AdminHome.vue'),
        meta: { roles: ['admin'], title: '管理后台首页' },
      },
      {
        path: 'admin/enterprises',
        name: 'admin-enterprises',
        component: () => import('@/views/AdminEnterpriseView.vue'),
        meta: { roles: ['admin'], title: '企业审核' },
      },
      {
        path: 'admin/jobs',
        name: 'admin-jobs',
        component: () => import('@/views/AdminJobView.vue'),
        meta: { roles: ['admin'], title: '岗位审核' },
      },
      {
        path: 'admin/users',
        name: 'admin-users',
        component: () => import('@/views/AdminUserView.vue'),
        meta: { roles: ['admin'], title: '用户管理' },
      },
      {
        path: 'admin/invitation-codes',
        name: 'admin-invitation-codes',
        component: () => import('@/views/AdminInvitationView.vue'),
        meta: { roles: ['admin'], title: '邀请码管理' },
      },
      {
        path: 'admin/notices',
        name: 'admin-notices',
        component: () => import('@/views/AdminNoticeView.vue'),
        meta: { roles: ['admin'], title: '公告管理' },
      },
      {
        path: 'messages',
        name: 'messages',
        component: () => import('@/views/MessageCenterView.vue'),
        meta: { roles: ['student', 'enterprise', 'admin'], title: '消息中心' },
      },
      {
        path: 'notices',
        name: 'notices',
        component: () => import('@/views/NoticeListView.vue'),
        meta: { roles: ['student', 'enterprise', 'admin'], title: '公告' },
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('@/views/ProfileView.vue'),
        meta: { roles: ['student', 'enterprise', 'admin'], title: '个人中心' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { public: true, title: '页面不存在' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const userStore = useUserStore()
  document.title = to.meta?.title
    ? `${to.meta.title} · 九江学院学生就业服务平台`
    : '九江学院学生就业服务平台'

  if (to.meta?.public) {
    // 已登录用户访问登录/注册页，直接回到自己的首页
    if (userStore.isLoggedIn && (to.name === 'login' || to.name === 'register')) {
      return userStore.homePath
    }
    return true
  }

  if (!userStore.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  const roles = to.meta?.roles
  if (roles && !roles.includes(userStore.role)) {
    return { name: 'forbidden' }
  }
  return true
})

export default router
