<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">投递处理</div>
        <div class="muted">共 {{ total }} 条投递；处理结果会自动通过站内消息通知学生</div>
      </div>
      <el-button @click="loadApplications">刷新</el-button>
    </div>

    <div class="page-card list-card">
      <div class="filter-row">
        <el-select v-model="jobId" class="job-select" clearable placeholder="全部岗位" @change="search">
          <el-option v-for="job in jobOptions" :key="job.id" :label="job.title" :value="job.id" />
        </el-select>
        <el-radio-group v-model="status" size="small" @change="search">
          <el-radio-button label="">全部状态</el-radio-button>
          <el-radio-button label="screening">待筛选</el-radio-button>
          <el-radio-button label="interviewing">面试中</el-radio-button>
          <el-radio-button label="hired">已录用</el-radio-button>
          <el-radio-button label="rejected">未通过</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="keyword"
          class="search"
          placeholder="搜索学生姓名 / 学号 / 岗位"
          clearable
          @keyup.enter="search"
          @clear="search"
        >
          <template #append>
            <el-button :icon="Search" @click="search" />
          </template>
        </el-input>
      </div>

      <el-table v-loading="loading" :data="applications" stripe empty-text="暂无投递记录">
        <el-table-column label="学生" min-width="180">
          <template #default="{ row }">
            <div class="strong">{{ row.student.name }}</div>
            <div class="muted">{{ row.student.student_no }} · {{ row.student.major || '专业未填' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="投递岗位" min-width="200">
          <template #default="{ row }">
            <div>{{ row.job.title }}</div>
            <div class="muted">{{ row.job.city }} · {{ row.job.job_type === 'internship' ? '实习' : row.job.job_type === 'campus' ? '校招' : '社招' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="投递时间" width="170">
          <template #default="{ row }">{{ row.created_at }}</template>
        </el-table-column>
        <el-table-column label="最近更新" width="170">
          <template #default="{ row }">{{ row.updated_at }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag disable-transitions :type="statusTag(row.status)" effect="light">{{ row.status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="openDetail(row)">查看简历</el-button>
            <el-button
              v-if="canAdvance(row.status)"
              text
              type="success"
              @click="openDetail(row)"
            >
              处理
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="total > pageSize" class="pager">
        <el-pagination
          layout="prev, pager, next"
          :current-page="page"
          :page-size="pageSize"
          :total="total"
          background
          @current-change="handlePage"
        />
      </div>
    </div>

    <el-drawer v-model="drawerVisible" title="简历与投递详情" size="560px">
      <div v-if="detail" class="drawer-body">
        <div class="drawer-title">{{ detail.student.name }} · {{ detail.job.title }}</div>
        <div class="muted">{{ detail.student.student_no }} · {{ detail.student.college || '学院未填' }}</div>

        <el-steps :active="stepActive" finish-status="success" align-center class="steps">
          <el-step title="待筛选" />
          <el-step title="面试中" />
          <el-step title="已录用" />
        </el-steps>
        <el-alert
          v-if="detail.status === 'rejected'"
          type="error"
          :closable="false"
          show-icon
          title="该投递已标记为未通过"
        />

        <el-descriptions :column="2" border size="small" class="desc">
          <el-descriptions-item label="姓名">{{ detail.student.name }}</el-descriptions-item>
          <el-descriptions-item label="学号">{{ detail.student.student_no }}</el-descriptions-item>
          <el-descriptions-item label="学院">{{ detail.student.college || '—' }}</el-descriptions-item>
          <el-descriptions-item label="专业">{{ detail.student.major || '—' }}</el-descriptions-item>
          <el-descriptions-item label="年级">{{ detail.student.grade || '—' }}</el-descriptions-item>
          <el-descriptions-item label="当前状态">
            <el-tag disable-transitions :type="statusTag(detail.status)" effect="light">{{ detail.status_name }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="联系电话">{{ detail.student.phone || '—' }}</el-descriptions-item>
          <el-descriptions-item label="邮箱">{{ detail.student.email || '—' }}</el-descriptions-item>
          <el-descriptions-item label="意向城市">{{ detail.student.intend_city || '—' }}</el-descriptions-item>
          <el-descriptions-item label="意向方向">{{ detail.student.intend_direction || '—' }}</el-descriptions-item>
          <el-descriptions-item label="薪资期望">
            {{ salaryExpect(detail.student) }}
          </el-descriptions-item>
          <el-descriptions-item label="投递时间">{{ detail.created_at }}</el-descriptions-item>
          <el-descriptions-item label="附件简历">
            <el-button
              v-if="detail.resume"
              text
              type="primary"
              size="small"
              @click="downloadAttachment"
            >
              {{ detail.resume.file_name }}（{{ detail.resume.file_size_text }}）
            </el-button>
            <span v-else class="muted">未上传附件</span>
          </el-descriptions-item>
        </el-descriptions>

        <div class="section-title block-title">自我评价</div>
        <p class="paragraph">{{ detail.student.self_introduction || '学生暂未填写自我评价' }}</p>

        <div class="section-title block-title">岗位要求</div>
        <p class="paragraph">{{ detail.job.title }} · {{ detail.job.city }}</p>

        <div class="action-box">
          <div class="section-title">处理投递</div>
          <div v-if="!canAdvance(detail.status)" class="muted">该投递已结束流转，如需调整请联系就业办。</div>
          <div v-else class="action-buttons">
            <el-button
              v-for="option in nextOptions(detail.status)"
              :key="option.value"
              :type="option.type"
              @click="openStatusDialog(option)"
            >
              {{ option.label }}
            </el-button>
          </div>
        </div>
      </div>
    </el-drawer>

    <el-dialog v-model="statusDialog" :title="`标记为「${pendingOption.label}」`" width="440px">
      <el-form label-width="80px">
        <el-form-item label="备注">
          <el-input
            v-model="remark"
            type="textarea"
            :rows="3"
            maxlength="200"
            show-word-limit
            placeholder="可填写面试时间、地点或未通过原因（会通知学生）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="statusDialog = false">取消</el-button>
        <el-button type="primary" :loading="updating" @click="confirmStatus">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import {
  getEnterpriseApplications,
  getEnterpriseApplicationDetail,
  getEnterpriseJobs,
  updateApplicationStatus,
} from '@/api/enterprise'
import { downloadFile } from '@/api/student'

const route = useRoute()

const loading = ref(false)
const updating = ref(false)
const applications = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const status = ref('')
const keyword = ref('')
const jobId = ref(route.query.job_id ? Number(route.query.job_id) : '')
const jobOptions = ref([])

const drawerVisible = ref(false)
const detail = ref(null)

const statusDialog = ref(false)
const pendingOption = ref({})
const remark = ref('')

const statusMap = {
  screening: { tag: 'warning', step: 0 },
  interviewing: { tag: 'primary', step: 1 },
  hired: { tag: 'success', step: 2 },
  rejected: { tag: 'danger', step: 1 },
}

const stepActive = computed(() => statusMap[detail.value?.status]?.step ?? 0)

function statusTag(value) {
  return statusMap[value]?.tag || 'info'
}

function canAdvance(value) {
  return ['screening', 'interviewing'].includes(value)
}

function nextOptions(value) {
  if (value === 'screening') {
    return [
      { value: 'interviewing', label: '安排面试', type: 'primary' },
      { value: 'rejected', label: '标记未通过', type: 'danger' },
    ]
  }
  if (value === 'interviewing') {
    return [
      { value: 'hired', label: '标记已录用', type: 'success' },
      { value: 'rejected', label: '标记未通过', type: 'danger' },
    ]
  }
  return []
}

function salaryExpect(student) {
  if (!student.salary_expect_min && !student.salary_expect_max) return '—'
  return `${student.salary_expect_min ?? '—'} - ${student.salary_expect_max ?? '—'} 元`
}

async function loadApplications() {
  loading.value = true
  try {
    const data = await getEnterpriseApplications({
      page: page.value,
      page_size: pageSize,
      status: status.value || undefined,
      job_id: jobId.value || undefined,
      keyword: keyword.value || undefined,
    })
    applications.value = data.list || []
    total.value = data.total || 0
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
  }
}

async function loadJobOptions() {
  try {
    const data = await getEnterpriseJobs({ page: 1, page_size: 50 })
    jobOptions.value = data.list || []
  } catch {
    // 提示已统一处理
  }
}

function search() {
  page.value = 1
  loadApplications()
}

function handlePage(value) {
  page.value = value
  loadApplications()
}

async function openDetail(row) {
  try {
    detail.value = await getEnterpriseApplicationDetail(row.id)
    drawerVisible.value = true
  } catch {
    // 提示已统一处理
  }
}

function downloadAttachment() {
  if (!detail.value?.resume) return
  downloadFile(detail.value.resume.download_url, detail.value.resume.file_name).catch(() => {
    ElMessage.error('下载失败，请稍后重试')
  })
}

function openStatusDialog(option) {
  pendingOption.value = option
  remark.value = ''
  statusDialog.value = true
}

async function confirmStatus() {
  if (!detail.value) return
  updating.value = true
  try {
    const data = await updateApplicationStatus(detail.value.id, {
      status: pendingOption.value.value,
      remark: remark.value || undefined,
    })
    detail.value = data
    statusDialog.value = false
    ElMessage.success('投递状态已更新，已通知学生')
    loadApplications()
  } catch {
    // 提示已统一处理
  } finally {
    updating.value = false
  }
}

onMounted(() => {
  loadJobOptions()
  loadApplications()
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

.list-card {
  padding-top: 16px;
}

.filter-row {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  align-items: center;
  margin-bottom: 14px;
}

.job-select {
  width: 200px;
}

.search {
  width: 260px;
  margin-left: auto;
}

.strong {
  font-weight: 600;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 18px;
}

.drawer-body {
  padding-bottom: 24px;
}

.drawer-title {
  font-size: 19px;
  font-weight: 700;
  margin-bottom: 6px;
}

.steps {
  margin: 22px 0;
}

.desc {
  margin-top: 12px;
}

.block-title {
  margin-top: 20px;
}

.paragraph {
  margin: 0;
  line-height: 1.9;
  color: #3d4a5c;
  white-space: pre-wrap;
}

.action-box {
  margin-top: 24px;
  padding: 16px;
  background: #f7f9fc;
  border-radius: 10px;
}

.action-buttons {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 8px;
}
</style>
