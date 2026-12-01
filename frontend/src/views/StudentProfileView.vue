<template>
  <div>
    <div class="page-card head-card">
      <div>
        <div class="page-title">简历与求职意向</div>
        <div class="muted">在线简历用于岗位投递；带 * 的求职意向为投递必填项</div>
      </div>
      <div class="completeness">
        <el-progress
          type="circle"
          :percentage="percent"
          :width="64"
          :status="percent === 100 ? 'success' : undefined"
        />
        <div class="completeness-text">
          <div>{{ percent === 100 ? '简历已完善' : '简历待完善' }}</div>
          <div v-if="profile.completeness?.missing?.length" class="muted">
            缺少：{{ profile.completeness.missing.join('、') }}
          </div>
          <div v-else class="muted">已满足投递条件</div>
        </div>
      </div>
    </div>

    <div class="page-card form-card" v-loading="loading">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="96px">
        <div class="group-title">基本信息</div>
        <el-row :gutter="24">
          <el-col :xs="24" :md="12">
            <el-form-item label="姓名" prop="name">
              <el-input v-model.trim="form.name" placeholder="请输入姓名" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="学号">
              <el-input :model-value="profile.student_no" disabled />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="学院">
              <el-input v-model.trim="form.college" placeholder="如：计算机与大数据科学学院" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="专业">
              <el-input v-model.trim="form.major" placeholder="如：数据科学与大数据技术" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="年级">
              <el-input v-model.trim="form.grade" placeholder="如：2024" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider />

        <div class="group-title">求职意向</div>
        <el-row :gutter="24">
          <el-col :xs="24" :md="12">
            <el-form-item label="意向城市">
              <el-select
                v-model="form.intend_city"
                filterable
                allow-create
                default-first-option
                clearable
                placeholder="选择或输入城市"
                style="width: 100%"
              >
                <el-option v-for="city in cities" :key="city" :label="city" :value="city" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="意向方向">
              <el-select v-model="form.intend_direction" clearable placeholder="请选择岗位方向" style="width: 100%">
                <el-option v-for="item in directions" :key="item.id" :label="item.name" :value="item.name" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="薪资期望">
              <div class="salary-row">
                <el-input-number v-model="form.salary_expect_min" :min="0" :step="500" :controls="false" placeholder="下限" />
                <span class="salary-sep">—</span>
                <el-input-number v-model="form.salary_expect_max" :min="0" :step="500" :controls="false" placeholder="上限" />
                <span class="unit">元/月</span>
              </div>
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider />

        <div class="group-title">
          附件简历
          <span class="group-hint">可选，支持 PDF / DOC / DOCX，单文件不超过 5MB</span>
        </div>
        <div v-if="resume" class="resume-box">
          <el-icon class="resume-icon"><Document /></el-icon>
          <div class="resume-info">
            <div class="resume-name">{{ resume.file_name }}</div>
            <div class="muted">{{ resume.file_size_text }} · 上传于 {{ resume.uploaded_at }}</div>
          </div>
          <el-button text type="primary" @click="downloadAttachment">下载</el-button>
          <el-upload
            :show-file-list="false"
            :http-request="handleUpload"
            :before-upload="beforeUpload"
            accept=".pdf,.doc,.docx"
          >
            <el-button text type="primary" :loading="uploading">重新上传</el-button>
          </el-upload>
          <el-button text type="danger" @click="removeResume">移除</el-button>
        </div>
        <div v-else class="resume-empty">
          <el-upload
            :show-file-list="false"
            :http-request="handleUpload"
            :before-upload="beforeUpload"
            accept=".pdf,.doc,.docx"
          >
            <el-button type="primary" plain :loading="uploading">
              <el-icon><Upload /></el-icon>
              上传附件简历
            </el-button>
          </el-upload>
          <span class="muted">上传后投递岗位时一并提交给企业；不上传则使用在线简历</span>
        </div>

        <el-form-item label="自我评价" class="intro-item">
          <el-input
            v-model="form.self_introduction"
            type="textarea"
            :rows="6"
            maxlength="2000"
            show-word-limit
            placeholder="介绍你的技能、项目经历与求职优势（投递必填）"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="saving" @click="save">保存简历与意向</el-button>
          <el-button @click="loadProfile">重置</el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, Upload } from '@element-plus/icons-vue'
import { getDirections } from '@/api/auth'
import {
  deleteResume,
  downloadFile,
  getResume,
  getStudentProfile,
  updateStudentProfile,
  uploadResume,
} from '@/api/student'

const cities = ['九江', '南昌', '赣州', '上饶', '宜春', '抚州', '吉安', '景德镇']

const formRef = ref()
const loading = ref(true)
const saving = ref(false)
const uploading = ref(false)
const profile = ref({})
const resume = ref(null)
const directions = ref([])

const form = reactive({
  name: '',
  college: '',
  major: '',
  grade: '',
  intend_city: '',
  intend_direction: '',
  salary_expect_min: null,
  salary_expect_max: null,
  self_introduction: '',
})

const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
}

const percent = computed(() => {
  if (!profile.value.completeness) return 0
  const missing = profile.value.completeness.missing?.length || 0
  return Math.round(((5 - missing) / 5) * 100)
})

function fillForm(data) {
  form.name = data.name || ''
  form.college = data.college || ''
  form.major = data.major || ''
  form.grade = data.grade || ''
  form.intend_city = data.intend_city || ''
  form.intend_direction = data.intend_direction || ''
  form.salary_expect_min = data.salary_expect_min ?? null
  form.salary_expect_max = data.salary_expect_max ?? null
  form.self_introduction = data.self_introduction || ''
}

async function loadProfile() {
  loading.value = true
  try {
    const data = await getStudentProfile()
    profile.value = data
    resume.value = data.resume || null
    fillForm(data)
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
  }
}

function beforeUpload(file) {
  const name = (file.name || '').toLowerCase()
  const okExt = ['.pdf', '.doc', '.docx'].some((ext) => name.endsWith(ext))
  if (!okExt) {
    ElMessage.error('简历仅支持 PDF、DOC、DOCX 格式')
    return false
  }
  if (file.size > 5 * 1024 * 1024) {
    ElMessage.error('简历文件不能超过 5MB')
    return false
  }
  return true
}

async function handleUpload({ file }) {
  uploading.value = true
  try {
    const data = await uploadResume(file)
    resume.value = data
    ElMessage.success('附件简历已上传')
  } catch {
    // 提示已统一处理
  } finally {
    uploading.value = false
  }
}

function downloadAttachment() {
  if (!resume.value) return
  downloadFile(resume.value.download_url, resume.value.file_name).catch(() => {
    ElMessage.error('下载失败，请稍后重试')
  })
}

async function removeResume() {
  try {
    await ElMessageBox.confirm(
      '移除后投递将只使用在线简历，历史投递的附件仍保留。确认移除？',
      '移除附件简历',
      { type: 'warning', confirmButtonText: '移除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  try {
    await deleteResume()
    resume.value = null
    ElMessage.success('已移除当前附件简历')
  } catch {
    // 提示已统一处理
  }
}

async function save() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  if (
    form.salary_expect_min !== null &&
    form.salary_expect_max !== null &&
    form.salary_expect_min > form.salary_expect_max
  ) {
    ElMessage.warning('薪资期望下限不能高于上限')
    return
  }

  saving.value = true
  try {
    const data = await updateStudentProfile({
      name: form.name,
      college: form.college || null,
      major: form.major || null,
      grade: form.grade || null,
      intend_city: form.intend_city || null,
      intend_direction: form.intend_direction || null,
      salary_expect_min: form.salary_expect_min ?? null,
      salary_expect_max: form.salary_expect_max ?? null,
      self_introduction: form.self_introduction || null,
    })
    profile.value = data
    fillForm(data)
    ElMessage.success('简历与求职意向已保存')
  } catch {
    // 提示已统一处理
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  loadProfile()
  try {
    directions.value = await getDirections()
  } catch {
    // 字典失败不影响编辑
  }
})
</script>

<style scoped>
.head-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 6px;
}

.completeness {
  display: flex;
  align-items: center;
  gap: 14px;
}

.completeness-text {
  font-size: 14px;
  line-height: 1.7;
}

.form-card {
  margin-top: 16px;
}

.group-title {
  font-size: 15px;
  font-weight: 600;
  color: #1f4b8f;
  margin-bottom: 16px;
}

.group-hint {
  font-size: 12px;
  font-weight: 400;
  color: #8a94a6;
  margin-left: 8px;
}

.resume-box {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 14px 16px;
  margin-bottom: 20px;
  background: #f7f9fc;
  border: 1px solid #e4ecf7;
  border-radius: 10px;
}

.resume-icon {
  font-size: 22px;
  color: #1f4b8f;
}

.resume-info {
  flex: 1;
  min-width: 200px;
}

.resume-name {
  font-weight: 600;
  margin-bottom: 4px;
  word-break: break-all;
}

.resume-empty {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  margin-bottom: 20px;
}

.intro-item {
  margin-top: 4px;
}

.salary-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.salary-row :deep(.el-input-number) {
  width: 110px;
}

.salary-sep {
  color: #8a94a6;
}

.unit {
  color: #8a94a6;
  font-size: 13px;
}
</style>
