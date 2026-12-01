<template>
  <div class="wrap">
    <div class="box">
      <div class="code">404</div>
      <div class="title">页面不存在</div>
      <div class="muted">地址可能输入有误，或者该功能尚未在 V1 版本开放。</div>
      <el-button type="primary" class="btn" @click="router.replace('/login')">返回登录页</el-button>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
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
}

.code {
  font-size: 56px;
  font-weight: 800;
  color: #8a94a6;
}

.title {
  font-size: 18px;
  font-weight: 600;
  margin: 8px 0;
}

.btn {
  margin-top: 18px;
}
</style>
