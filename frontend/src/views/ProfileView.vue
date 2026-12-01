<template>
  <div>
    <div class="page-card">
      <div class="head">
        <div class="section-title">账号资料</div>
        <el-tag effect="plain">{{ profile.role_name || userStore.roleName }}</el-tag>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="登录账号">{{ profile.username }}</el-descriptions-item>
        <el-descriptions-item label="账号状态">
          {{ profile.status === 'active' ? '正常' : '已禁用' }}
        </el-descriptions-item>
        <template v-if="profile.role === 'student'">
          <el-descriptions-item label="姓名">{{ profile.profile?.name }}</el-descriptions-item>
          <el-descriptions-item label="学号">{{ profile.profile?.student_no }}</el-descriptions-item>
          <el-descriptions-item label="学院">{{ profile.profile?.college }}</el-descriptions-item>
          <el-descriptions-item label="专业">{{ profile.profile?.major }}</el-descriptions-item>
          <el-descriptions-item label="年级">{{ profile.profile?.grade }}</el-descriptions-item>
        </template>
        <template v-else-if="profile.role === 'enterprise'">
          <el-descriptions-item label="企业名称">{{ profile.profile?.enterprise_name }}</el-descriptions-item>
          <el-descriptions-item label="审核状态">{{ auditText }}</el-descriptions-item>
        </template>
      </el-descriptions>
    </div>

    <div class="page-card block">
      <div class="section-title">联系方式</div>
      <el-form :model="contactForm" label-width="80px" class="narrow-form">
        <el-form-item label="手机号">
          <el-input v-model.trim="contactForm.phone" placeholder="用于接收通知" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model.trim="contactForm.email" placeholder="选填" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="saveContact">保存联系方式</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="page-card block">
      <div class="section-title">修改密码</div>
      <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-width="80px" class="narrow-form">
        <el-form-item label="原密码" prop="old_password">
          <el-input v-model="pwdForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码" prop="new_password">
          <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="6～64 位" />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm">
          <el-input v-model="pwdForm.confirm" type="password" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="changing" @click="submitPassword">修改密码</el-button>
        </el-form-item>
      </el-form>
      <div class="muted">修改成功后当前登录会失效，需要重新登录。</div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store/user'
import { changePassword, getProfile, updateProfile } from '@/api/auth'

const userStore = useUserStore()
const router = useRouter()

const profile = ref({})
const saving = ref(false)
const changing = ref(false)

const contactForm = reactive({ phone: '', email: '' })
const pwdFormRef = ref()
const pwdForm = reactive({ old_password: '', new_password: '', confirm: '' })

const auditText = computed(() => {
  const map = { pending: '待审核', approved: '已通过', rejected: '已驳回' }
  return map[profile.value.profile?.audit_status] || '—'
})

const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度 6～64 位', trigger: 'blur' },
  ],
  confirm: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    {
      validator: (_, value, callback) => {
        if (value !== pwdForm.new_password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
}

onMounted(async () => {
  try {
    profile.value = await getProfile()
    contactForm.phone = profile.value.phone || ''
    contactForm.email = profile.value.email || ''
    userStore.setUser({ ...profile.value })
  } catch {
    // 提示已统一处理
  }
})

async function saveContact() {
  saving.value = true
  try {
    const data = await updateProfile({
      phone: contactForm.phone || null,
      email: contactForm.email || null,
    })
    profile.value = data
    userStore.setUser({ ...data })
    ElMessage.success('联系方式已保存')
  } catch {
    // 提示已统一处理
  } finally {
    saving.value = false
  }
}

async function submitPassword() {
  const valid = await pwdFormRef.value?.validate().catch(() => false)
  if (!valid) return
  changing.value = true
  try {
    await changePassword({
      old_password: pwdForm.old_password,
      new_password: pwdForm.new_password,
    })
    ElMessage.success('密码已修改，请重新登录')
    userStore.clear()
    router.replace('/login')
  } catch {
    // 提示已统一处理
  } finally {
    changing.value = false
  }
}
</script>

<style scoped>
.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.block {
  margin-top: 16px;
}

.narrow-form {
  max-width: 480px;
}
</style>
