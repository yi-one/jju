<template>
  <div class="wrap">
    <div class="box">
      <div class="code">403</div>
      <div class="title">当前账号无权访问该页面</div>
      <div class="muted">
        如果你是校园网外用户，平台仅允许校园网网段访问；如已在校内，请联系就业办管理员核对角色权限。
      </div>
      <div class="actions">
        <el-button type="primary" @click="goHome">回到我的首页</el-button>
        <el-button @click="goLogin">重新登录</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'

const router = useRouter()
const userStore = useUserStore()

function goHome() {
  router.replace(userStore.isLoggedIn ? userStore.homePath : '/login')
}

function goLogin() {
  userStore.clear()
  router.replace('/login')
}
</script>

<style scoped>
.wrap {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
}

.box {
  text-align: center;
  background: #fff;
  padding: 40px 48px;
  border-radius: 16px;
  box-shadow: 0 12px 30px rgba(31, 45, 61, 0.1);
  max-width: 92vw;
}

.code {
  font-size: 56px;
  font-weight: 800;
  color: #1f4b8f;
  letter-spacing: 2px;
}

.title {
  font-size: 18px;
  font-weight: 600;
  margin: 8px 0;
}

.actions {
  margin-top: 20px;
  display: flex;
  gap: 12px;
  justify-content: center;
}
</style>
