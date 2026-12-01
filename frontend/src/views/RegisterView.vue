<template>
  <div class="register-page">
    <div class="register-card">
      <div class="head">
        <div>
          <div class="title">注册账号</div>
          <div class="muted">学生需学号 + 邀请码；企业注册后需等待就业办审核</div>
        </div>
        <el-link type="primary" underline="never" @click="router.push('/login')">返回登录</el-link>
      </div>

      <el-tabs v-model="activeTab" class="tabs">
        <!-- 学生注册 -->
        <el-tab-pane label="学生注册" name="student">
          <el-form ref="studentFormRef" :model="studentForm" :rules="studentRules" label-width="96px">
            <el-form-item label="登录账号" prop="username">
              <el-input v-model.trim="studentForm.username" placeholder="4～50 位字母、数字或下划线" />
            </el-form-item>
            <el-form-item label="登录密码" prop="password">
              <el-input v-model="studentForm.password" type="password" show-password placeholder="至少 6 位" />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirmPassword">
              <el-input v-model="studentForm.confirmPassword" type="password" show-password placeholder="再次输入密码" />
            </el-form-item>
            <el-form-item label="学号" prop="student_no">
              <el-input v-model.trim="studentForm.student_no" maxlength="11" placeholder="11 位数字，前 4 位为入学年份" />
            </el-form-item>
            <el-form-item label="姓名" prop="name">
              <el-input v-model.trim="studentForm.name" placeholder="请输入真实姓名" />
            </el-form-item>
            <el-form-item label="专业" prop="major">
              <el-select v-model="studentForm.major" placeholder="请选择专业" style="width: 100%">
                <el-option v-for="m in majors" :key="m" :label="m" :value="m" />
              </el-select>
            </el-form-item>
            <el-form-item label="邀请码" prop="invite_code">
              <el-input v-model.trim="studentForm.invite_code" placeholder="向就业办领取，示例：JJU2026001" />
            </el-form-item>
            <el-form-item label="手机号">
              <el-input v-model.trim="studentForm.phone" placeholder="选填" />
            </el-form-item>
            <el-form-item label="邮箱">
              <el-input v-model.trim="studentForm.email" placeholder="选填" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="loading" @click="submitStudent">提交注册</el-button>
              <el-button @click="resetStudent">重置</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- 企业注册 -->
        <el-tab-pane label="企业注册" name="enterprise">
          <el-alert
            type="info"
            :closable="false"
            show-icon
            title="企业账号提交后进入待审核队列，审核通过后才能发布岗位。"
            class="alert"
          />
          <el-form ref="enterpriseFormRef" :model="enterpriseForm" :rules="enterpriseRules" label-width="96px">
            <el-form-item label="登录账号" prop="username">
              <el-input v-model.trim="enterpriseForm.username" placeholder="4～50 位字母、数字或下划线" />
            </el-form-item>
            <el-form-item label="登录密码" prop="password">
              <el-input v-model="enterpriseForm.password" type="password" show-password placeholder="至少 6 位" />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirmPassword">
              <el-input v-model="enterpriseForm.confirmPassword" type="password" show-password placeholder="再次输入密码" />
            </el-form-item>
            <el-form-item label="企业名称" prop="name">
              <el-input v-model.trim="enterpriseForm.name" placeholder="示例 / 脱敏名称，不用真实全称" />
            </el-form-item>
            <el-form-item label="信用代码">
              <el-input v-model.trim="enterpriseForm.credit_code" placeholder="选填，演示用脱敏串" />
            </el-form-item>
            <el-form-item label="所属行业">
              <el-input v-model.trim="enterpriseForm.industry" placeholder="选填，如 软件和信息技术服务业" />
            </el-form-item>
            <el-form-item label="人员规模">
              <el-select v-model="enterpriseForm.scale" placeholder="选填" clearable style="width: 100%">
                <el-option v-for="s in scales" :key="s" :label="s" :value="s" />
              </el-select>
            </el-form-item>
            <el-form-item label="联系人">
              <el-input v-model.trim="enterpriseForm.contact_person" placeholder="选填" />
            </el-form-item>
            <el-form-item label="联系电话">
              <el-input v-model.trim="enterpriseForm.contact_phone" placeholder="选填" />
            </el-form-item>
            <el-form-item label="企业简介">
              <el-input v-model="enterpriseForm.intro" type="textarea" :rows="3" maxlength="500" show-word-limit placeholder="选填" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="loading" @click="submitEnterprise">提交注册</el-button>
              <el-button @click="resetEnterprise">重置</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { registerEnterprise, registerStudent } from '@/api/auth'

const router = useRouter()
const activeTab = ref('student')
const loading = ref(false)

const majors = [
  '数据科学与大数据技术',
  '计算机科学与技术',
  '软件工程',
  '网络工程',
  '人工智能',
  '信息管理与信息系统',
]

const scales = ['20 人以下', '20-99 人', '100-499 人', '500-999 人', '1000 人以上']

const usernameRule = [
  { required: true, message: '请输入登录账号', trigger: 'blur' },
  { pattern: /^[A-Za-z0-9_]{4,50}$/, message: '4～50 位字母、数字或下划线', trigger: 'blur' },
]
const passwordRule = [
  { required: true, message: '请输入登录密码', trigger: 'blur' },
  { min: 6, max: 64, message: '密码长度 6～64 位', trigger: 'blur' },
]

function makeConfirmRule(form) {
  return [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    {
      validator: (_, value, callback) => {
        if (value !== form.password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ]
}

// 学生
const studentFormRef = ref()
const studentForm = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  student_no: '',
  name: '',
  major: '',
  invite_code: '',
  phone: '',
  email: '',
})
const studentRules = {
  username: usernameRule,
  password: passwordRule,
  confirmPassword: makeConfirmRule(studentForm),
  student_no: [
    { required: true, message: '请输入学号', trigger: 'blur' },
    { pattern: /^\d{11}$/, message: '学号为 11 位数字', trigger: 'blur' },
  ],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  invite_code: [{ required: true, message: '请输入邀请码', trigger: 'blur' }],
}

async function submitStudent() {
  const valid = await studentFormRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const payload = {
      username: studentForm.username,
      password: studentForm.password,
      student_no: studentForm.student_no,
      name: studentForm.name,
      major: studentForm.major || null,
      invite_code: studentForm.invite_code,
      phone: studentForm.phone || null,
      email: studentForm.email || null,
    }
    await registerStudent(payload)
    ElMessage.success('注册成功，请使用账号登录')
    router.push('/login')
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
  }
}

function resetStudent() {
  studentFormRef.value?.resetFields()
}

// 企业
const enterpriseFormRef = ref()
const enterpriseForm = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  name: '',
  credit_code: '',
  industry: '',
  scale: '',
  contact_person: '',
  contact_phone: '',
  intro: '',
})
const enterpriseRules = {
  username: usernameRule,
  password: passwordRule,
  confirmPassword: makeConfirmRule(enterpriseForm),
  name: [
    { required: true, message: '请输入企业名称', trigger: 'blur' },
    { min: 2, max: 100, message: '企业名称长度 2～100 字', trigger: 'blur' },
  ],
}

async function submitEnterprise() {
  const valid = await enterpriseFormRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    await registerEnterprise({
      username: enterpriseForm.username,
      password: enterpriseForm.password,
      name: enterpriseForm.name,
      credit_code: enterpriseForm.credit_code || null,
      industry: enterpriseForm.industry || null,
      scale: enterpriseForm.scale || null,
      contact_person: enterpriseForm.contact_person || null,
      contact_phone: enterpriseForm.contact_phone || null,
      intro: enterpriseForm.intro || null,
    })
    ElMessage.success('企业资料已提交，等待就业办审核')
    router.push('/login')
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
  }
}

function resetEnterprise() {
  enterpriseFormRef.value?.resetFields()
}
</script>

<style scoped>
.register-page {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding: 40px 16px;
  background: linear-gradient(180deg, #eef3fb, #f7f9fc);
}

.register-card {
  width: 640px;
  max-width: 96vw;
  background: #fff;
  border-radius: 16px;
  padding: 24px 32px 12px;
  box-shadow: 0 16px 40px rgba(31, 75, 143, 0.12);
}

.head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 8px;
}

.title {
  font-size: 20px;
  font-weight: 600;
}

.alert {
  margin-bottom: 16px;
}
</style>
