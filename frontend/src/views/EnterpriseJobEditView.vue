<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">{{ isEdit ? '编辑岗位' : '发布岗位' }}</div>
        <div class="muted">提交后进入就业办审核，审核通过后学生端可见</div>
      </div>
      <div class="head-actions">
        <el-button @click="router.push('/enterprise/jobs')">返回列表</el-button>
        <el-button type="primary" :loading="saving" @click="submit">提交审核</el-button>
      </div>
    </div>

    <el-alert
      v-if="isEdit && job.audit_status === 'rejected'"
      class="page-card"
      type="error"
      :closable="false"
      show-icon
      title="该岗位此前被驳回"
      :description="`${job.audit_remark || '请修改后重新提交'}；保存后将重新进入审核队列。`"
    />
    <el-alert
      v-else-if="isEdit && job.audit_status === 'approved'"
      class="page-card"
      type="warning"
      :closable="false"
      show-icon
      title="修改已通过的岗位需要重新审核"
      description="保存后岗位将暂时从学生端下线，待就业办重新审核通过后恢复展示。"
    />

    <div class="page-card form-card" v-loading="loading">
      <el-form label-width="100px" :model="form">
        <el-row :gutter="20">
          <el-col :xs="24" :md="12">
            <el-form-item label="岗位名称" required>
              <el-input v-model="form.title" maxlength="100" show-word-limit placeholder="如：前端开发实习生" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="岗位类型" required>
              <el-radio-group v-model="form.job_type">
                <el-radio-button label="internship">实习</el-radio-button>
                <el-radio-button label="campus">校招</el-radio-button>
                <el-radio-button label="social">社招</el-radio-button>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="岗位方向" required>
              <el-select
                v-model="form.direction"
                filterable
                allow-create
                default-first-option
                placeholder="请选择或输入方向"
              >
                <el-option v-for="item in directions" :key="item.id" :label="item.name" :value="item.name" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="工作城市" required>
              <el-select v-model="form.city" filterable allow-create default-first-option placeholder="请选择或输入城市">
                <el-option v-for="city in cities" :key="city" :label="city" :value="city" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="薪资区间" required>
              <div class="salary-row">
                <el-input-number v-model="form.salary_min" :min="0" :max="200000" :step="500" controls-position="right" />
                <span class="dash">—</span>
                <el-input-number v-model="form.salary_max" :min="0" :max="200000" :step="500" controls-position="right" />
                <span class="unit">元 / 月</span>
              </div>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="学历要求">
              <el-radio-group v-model="form.education">
                <el-radio-button v-for="item in educations" :key="item" :label="item">{{ item }}</el-radio-button>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="岗位职责" required>
              <el-input
                v-model="form.responsibility"
                type="textarea"
                :rows="5"
                maxlength="5000"
                show-word-limit
                placeholder="描述日常工作内容、参与的项目与协作方式"
              />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="任职要求" required>
              <el-input
                v-model="form.requirement"
                type="textarea"
                :rows="5"
                maxlength="5000"
                show-word-limit
                placeholder="描述技能要求、经验要求与加分项"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <div class="submit-row">
        <el-button @click="resetForm">重置</el-button>
        <el-button type="primary" :loading="saving" @click="submit">
          {{ isEdit ? '保存并重新提交审核' : '提交审核' }}
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getDirections } from '@/api/auth'
import {
  createEnterpriseJob,
  getEnterpriseJob,
  updateEnterpriseJob,
} from '@/api/enterprise'

const route = useRoute()
const router = useRouter()

const jobId = computed(() => Number(route.params.id || 0))
const isEdit = computed(() => jobId.value > 0)

const loading = ref(false)
const saving = ref(false)
const directions = ref([])
const job = reactive({ audit_status: '', audit_remark: '' })

const cities = ['九江', '南昌', '赣州', '上饶', '宜春', '吉安', '抚州', '景德镇', '萍乡', '新余', '鹰潭']
const educations = ['不限', '大专', '本科', '硕士', '博士']

const emptyForm = () => ({
  title: '',
  job_type: 'campus',
  direction: '',
  city: '九江',
  salary_min: 3000,
  salary_max: 6000,
  education: '本科',
  responsibility: '',
  requirement: '',
})

const form = reactive(emptyForm())

function resetForm() {
  Object.assign(form, emptyForm())
  if (isEdit.value) {
    loadJob()
  }
}

async function loadJob() {
  loading.value = true
  try {
    const data = await getEnterpriseJob(jobId.value)
    Object.assign(job, data)
    Object.assign(form, {
      title: data.title,
      job_type: data.job_type,
      direction: data.direction,
      city: data.city,
      salary_min: data.salary_min,
      salary_max: data.salary_max,
      education: data.education || '不限',
      responsibility: data.responsibility,
      requirement: data.requirement,
    })
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
  }
}

function validate() {
  if (!form.title || form.title.trim().length < 2) return '请填写岗位名称（至少 2 个字）'
  if (!form.direction) return '请选择岗位方向'
  if (!form.city) return '请选择工作城市'
  if (form.salary_min === null || form.salary_max === null) return '请填写薪资区间'
  if (form.salary_min > form.salary_max) return '薪资下限不能高于上限'
  if (!form.responsibility || form.responsibility.trim().length < 5) return '请填写岗位职责（至少 5 个字）'
  if (!form.requirement || form.requirement.trim().length < 5) return '请填写任职要求（至少 5 个字）'
  return ''
}

async function submit() {
  const error = validate()
  if (error) {
    ElMessage.warning(error)
    return
  }
  saving.value = true
  try {
    const payload = { ...form, education: form.education === '不限' ? '' : form.education }
    if (isEdit.value) {
      await updateEnterpriseJob(jobId.value, payload)
      ElMessage.success('岗位已保存并重新提交审核')
    } else {
      await createEnterpriseJob(payload)
      ElMessage.success('岗位已提交审核')
    }
    router.push('/enterprise/jobs')
  } catch {
    // 提示已统一处理
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    directions.value = await getDirections()
  } catch {
    // 提示已统一处理
  }
  if (isEdit.value) {
    loadJob()
  }
})
</script>

<style scoped>
.page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 6px;
}

.head-actions {
  display: flex;
  gap: 10px;
}

.form-card {
  margin-top: 16px;
}

.salary-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.dash {
  color: #8a94a6;
}

.unit {
  color: #8a94a6;
  font-size: 13px;
}

.submit-row {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding-top: 8px;
}
</style>
