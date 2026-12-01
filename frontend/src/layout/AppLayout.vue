<template>
  <div class="layout">
    <el-container class="layout-inner">
      <el-header class="header">
        <div class="brand">
          <div class="logo">JJU</div>
          <div>
            <div class="title">学生就业服务平台</div>
            <div class="sub">校园网内网访问 · {{ version }}</div>
          </div>
        </div>

        <div class="user-area">
          <el-tooltip content="公告" placement="bottom">
            <el-button class="icon-btn" text :icon="Document" @click="router.push('/notices')" />
          </el-tooltip>
          <el-tooltip content="消息中心" placement="bottom">
            <el-badge :value="unread" :hidden="unread === 0" :max="99" class="bell">
              <el-button class="icon-btn" text :icon="Bell" @click="router.push('/messages')" />
            </el-badge>
          </el-tooltip>
          <el-tag class="role-tag" effect="plain" round>{{ roleName }}</el-tag>
          <el-dropdown trigger="click" @command="handleCommand">
            <span class="user-name">
              {{ displayName }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-container class="body">
        <el-aside width="210px" class="aside">
          <el-menu :default-active="route.path" router class="menu">
            <el-menu-item v-for="item in menus" :key="item.path" :index="item.path">
              <el-icon><component :is="item.icon" /></el-icon>
              <span>{{ item.label }}</span>
            </el-menu-item>
          </el-menu>
        </el-aside>

        <el-main class="main">
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Bell, Document } from '@element-plus/icons-vue'
import { useUserStore } from '@/store/user'
import { logout as apiLogout } from '@/api/auth'
import { getUnreadCount } from '@/api/message'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const version = 'V6'
const roleName = computed(() => userStore.roleName || '访客')
const displayName = computed(() => userStore.displayName || userStore.user?.username || '')
const unread = ref(0)
let timer = null

const MENU_BY_ROLE = {
  student: [
    { path: '/student/home', label: '我的首页', icon: 'HomeFilled' },
    { path: '/analytics', label: '数据大屏', icon: 'DataAnalysis' },
    { path: '/analytics/alumni', label: '往届就业', icon: 'TrendCharts' },
    { path: '/analytics/algorithm', label: '算法演示', icon: 'DataLine' },
    { path: '/jobs', label: '岗位浏览', icon: 'Briefcase' },
    { path: '/student/favorites', label: '我的收藏', icon: 'Star' },
    { path: '/student/applications', label: '我的投递', icon: 'Tickets' },
    { path: '/student/profile', label: '简历与意向', icon: 'Document' },
    { path: '/messages', label: '消息中心', icon: 'ChatDotRound' },
    { path: '/profile', label: '个人中心', icon: 'User' },
  ],
  enterprise: [
    { path: '/enterprise/home', label: '企业首页', icon: 'HomeFilled' },
    { path: '/analytics', label: '数据大屏', icon: 'DataAnalysis' },
    { path: '/analytics/alumni', label: '往届就业', icon: 'TrendCharts' },
    { path: '/analytics/algorithm', label: '算法演示', icon: 'DataLine' },
    { path: '/enterprise/profile', label: '企业资料', icon: 'OfficeBuilding' },
    { path: '/enterprise/jobs', label: '岗位管理', icon: 'Briefcase' },
    { path: '/enterprise/applications', label: '投递处理', icon: 'Tickets' },
    { path: '/messages', label: '消息中心', icon: 'ChatDotRound' },
    { path: '/profile', label: '个人中心', icon: 'User' },
  ],
  admin: [
    { path: '/admin/home', label: '管理首页', icon: 'HomeFilled' },
    { path: '/analytics', label: '数据大屏', icon: 'DataAnalysis' },
    { path: '/analytics/alumni', label: '往届就业', icon: 'TrendCharts' },
    { path: '/analytics/algorithm', label: '算法演示', icon: 'DataLine' },
    { path: '/admin/enterprises', label: '企业审核', icon: 'Checked' },
    { path: '/admin/jobs', label: '岗位审核', icon: 'DocumentChecked' },
    { path: '/admin/users', label: '用户管理', icon: 'User' },
    { path: '/admin/invitation-codes', label: '邀请码管理', icon: 'Key' },
    { path: '/admin/notices', label: '公告管理', icon: 'Bell' },
    { path: '/messages', label: '消息中心', icon: 'ChatDotRound' },
    { path: '/profile', label: '个人中心', icon: 'Setting' },
  ],
}

const menus = computed(() => MENU_BY_ROLE[userStore.role] || [])

async function refreshUnread() {
  if (!userStore.isLoggedIn) {
    unread.value = 0
    return
  }
  try {
    const data = await getUnreadCount()
    unread.value = data.count || 0
  } catch {
    // 静默失败，不打断页面
  }
}

watch(() => route.path, refreshUnread)

onMounted(() => {
  refreshUnread()
  timer = setInterval(refreshUnread, 60000)
})

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})

async function handleCommand(command) {
  if (command === 'profile') {
    router.push('/profile')
    return
  }
  if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '退出登录', {
        confirmButtonText: '退出',
        cancelButtonText: '取消',
        type: 'warning',
      })
    } catch {
      return
    }
    try {
      await apiLogout()
    } catch {
      // 后端不可用时仍然清理本地登录态
    }
    userStore.clear()
    ElMessage.success('已退出登录')
    router.push('/login')
  }
}
</script>

<style scoped>
.layout {
  height: 100%;
}

.layout-inner {
  height: 100%;
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(90deg, #1f4b8f, #2f6fd0);
  color: #fff;
  height: 68px;
  box-shadow: 0 2px 10px rgba(31, 75, 143, 0.25);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.16);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  letter-spacing: 1px;
}

.title {
  font-size: 17px;
  font-weight: 600;
  line-height: 1.2;
}

.sub {
  font-size: 12px;
  opacity: 0.8;
}

.user-area {
  display: flex;
  align-items: center;
  gap: 12px;
}

.icon-btn {
  color: #fff;
  font-size: 18px;
}

.bell {
  display: inline-flex;
}

.bell :deep(.el-badge__content) {
  border: none;
}

.role-tag {
  background: rgba(255, 255, 255, 0.14);
  border-color: rgba(255, 255, 255, 0.4);
  color: #fff;
}

.user-name {
  color: #fff;
  display: flex;
  align-items: center;
  gap: 4px;
  cursor: pointer;
  font-size: 14px;
}

.body {
  height: calc(100% - 68px);
}

.aside {
  background: #fff;
  border-right: 1px solid #ebeef5;
}

.menu {
  border-right: none;
  padding-top: 8px;
}

.main {
  padding: 20px;
  overflow-y: auto;
}
</style>
