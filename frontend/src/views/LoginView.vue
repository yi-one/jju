<template>
  <div class="login-page">
    <div class="login-card">
      <div class="brand">
        <div class="logo">JJU</div>
        <div>
          <div class="title">学生就业服务平台</div>
          <div class="sub">仅校园网内可访问 · 教学演示环境</div>
        </div>
      </div>

      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large" @submit.prevent="handleLogin">
        <el-form-item label="登录账号" prop="username">
          <el-input v-model.trim="form.username" placeholder="请输入登录账号" clearable>
            <template #prefix><el-icon><User /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" placeholder="请输入密码" show-password @keyup.enter="handleLogin">
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>

        <el-button type="primary" class="submit-btn" :loading="loading" @click="handleLogin">
          登录
        </el-button>
      </el-form>

      <div class="register-line">
        还没有账号？
        <el-link type="primary" underline="never" @click="router.push('/register')">去注册</el-link>
      </div>

      <el-divider>演示账号（一键填入）</el-divider>
      <div class="demo-accounts">
        <el-button v-for="item in demos" :key="item.username" size="small" plain @click="fill(item)">
          {{ item.label }} {{ item.username }}
        </el-button>
      </div>
      <div class="muted tip">初始密码均为 123456；仅用于答辩演示。</div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store/user'
import { login } from '@/api/auth'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

const rules = {
  username: [
    { required: true, message: '请输入登录账号', trigger: 'blur' },
    { pattern: /^[A-Za-z0-9_]{4,50}$/, message: '账号为 4～50 位字母、数字或下划线', trigger: 'blur' },
  ],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const demos = [
  { label: '学生', username: 'stu001' },
  { label: '企业', username: 'ent001' },
  { label: '管理员', username: 'admin' },
]

function fill(item) {
  form.username = item.username
  form.password = '123456'
}

async function handleLogin() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const data = await login({ ...form })
    userStore.setLogin(data)
    ElMessage.success(`欢迎回来，${data.user.profile?.name || data.user.username}`)
    const redirect = route.query.redirect
    router.replace(redirect || data.user.home_path || '/')
  } catch {
    // 错误提示已由 axios 拦截器统一处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at 15% 20%, #2f6fd0, #12305e 55%, #0b1b35);
  padding: 24px;
}

.login-card {
  width: 420px;
  max-width: 92vw;
  background: #fff;
  border-radius: 16px;
  padding: 32px 32px 24px;
  box-shadow: 0 24px 60px rgba(8, 25, 58, 0.35);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 24px;
}

.logo {
  width: 46px;
  height: 46px;
  border-radius: 12px;
  background: linear-gradient(135deg, #2f6fd0, #1f4b8f);
  color: #fff;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

.title {
  font-size: 19px;
  font-weight: 600;
}

.sub {
  font-size: 12px;
  color: #8a94a6;
  margin-top: 2px;
}

.submit-btn {
  width: 100%;
  margin-top: 4px;
}

.register-line {
  margin-top: 14px;
  text-align: center;
  font-size: 13px;
  color: #606c80;
}

.demo-accounts {
  display: flex;
  gap: 8px;
  justify-content: center;
  flex-wrap: wrap;
}

.tip {
  text-align: center;
  margin-top: 10px;
}
</style>
