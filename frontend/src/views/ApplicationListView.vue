<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">我的投递</div>
        <div class="muted">共 {{ total }} 条投递记录，企业处理后会更新状态并发送站内消息</div>
      </div>
      <el-button type="primary" plain @click="router.push('/jobs')">
        <el-icon><Search /></el-icon>
        继续浏览岗位
      </el-button>
    </div>

    <div class="page-card list-card">
      <div class="filter-row">
        <el-radio-group v-model="status" size="small" @change="search">
          <el-radio-button label="">全部</el-radio-button>
          <el-radio-button label="screening">待筛选</el-radio-button>
          <el-radio-button label="interviewing">面试中</el-radio-button>
          <el-radio-button label="hired">已录用</el-radio-button>
          <el-radio-button label="rejected">未通过</el-radio-button>
        </el-radio-group>
      </div>

      <el-table
        v-loading="loading"
        :data="applications"
        stripe
        class="table"
        empty-text="暂无投递记录，去岗位列表投递第一份简历吧"
        @row-click="openDetail"
      >
        <el-table-column label="岗位" min-width="240">
          <template #default="{ row }">
            <div class="job-title">{{ row.job.title }}</div>
            <div class="muted">{{ row.job.enterprise_name }}</div>
          </template>
        </el-table-column>
        <el-table-column label="薪资" width="120">
          <template #default="{ row }">
            <span class="salary">{{ row.job.salary_text }}</span>
          </template>
        </el-table-column>
        <el-table-column label="城市" width="90">
          <template #default="{ row }">{{ row.job.city }}</template>
        </el-table-column>
        <el-table-column label="投递时间" width="170">
          <template #default="{ row }">{{ row.created_at }}</template>
        </el-table-column>
        <el-table-column label="当前状态" width="110">
          <template #default="{ row }">
            <el-tag disable-transitions :type="statusTag(row.status)" effect="light">{{ row.status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click.stop="openDetail(row)">查看</el-button>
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

    <el-drawer v-model="drawerVisible" title="投递详情" size="480px">
      <div v-if="detail" class="drawer-body">
        <div class="drawer-title">{{ detail.job.title }}</div>
        <div class="muted">{{ detail.enterprise?.name || detail.job.enterprise_name }}</div>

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
          title="很遗憾，本次投递未通过"
          description="可以继续浏览其他岗位，完善简历后再次投递。"
        />

        <el-descriptions :column="1" border size="small" class="desc">
          <el-descriptions-item label="当前状态">
            <el-tag disable-transitions :type="statusTag(detail.status)" effect="light">{{ detail.status_name }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="投递时间">{{ detail.created_at }}</el-descriptions-item>
          <el-descriptions-item label="最近更新">{{ detail.updated_at }}</el-descriptions-item>
          <el-descriptions-item label="岗位薪资">{{ detail.job.salary_text }}</el-descriptions-item>
          <el-descriptions-item label="工作城市">{{ detail.job.city }}</el-descriptions-item>
          <el-descriptions-item label="岗位方向">{{ detail.job.direction }}</el-descriptions-item>
          <el-descriptions-item label="使用简历">
            在线简历
            <template v-if="detail.resume">
              <el-divider direction="vertical" />
              <el-button text type="primary" size="small" @click="downloadAttachment">
                {{ detail.resume.file_name }}
              </el-button>
            </template>
            <span v-else class="muted">（未上传附件）</span>
          </el-descriptions-item>
        </el-descriptions>

        <div class="section-title block-title">岗位职责</div>
        <p class="paragraph">{{ detail.job.responsibility || '暂无' }}</p>

        <div class="section-title block-title">任职要求</div>
        <p class="paragraph">{{ detail.job.requirement || '暂无' }}</p>

        <el-button type="primary" class="detail-btn" @click="router.push(`/jobs/${detail.job.id}`)">
          查看岗位详情
        </el-button>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { downloadFile, getApplicationDetail, getApplications } from '@/api/student'

const router = useRouter()

const loading = ref(false)
const applications = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const status = ref('')

const drawerVisible = ref(false)
const detail = ref(null)

const statusMap = {
  screening: { tag: 'warning', step: 0 },
  interviewing: { tag: 'primary', step: 1 },
  hired: { tag: 'success', step: 3 },
  rejected: { tag: 'danger', step: 1 },
}

const stepActive = computed(() => statusMap[detail.value?.status]?.step ?? 0)

function statusTag(value) {
  return statusMap[value]?.tag || 'info'
}

async function loadApplications() {
  loading.value = true
  try {
    const data = await getApplications({
      page: page.value,
      page_size: pageSize,
      status: status.value || undefined,
    })
    applications.value = data.list || []
    total.value = data.total || 0
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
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
    detail.value = await getApplicationDetail(row.id)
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

onMounted(loadApplications)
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
  margin-bottom: 14px;
}

.table {
  width: 100%;
}

.table :deep(.el-table__row) {
  cursor: pointer;
}

.job-title {
  font-weight: 600;
  color: #1f2d3d;
  margin-bottom: 4px;
}

.salary {
  color: #e6532f;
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
  font-size: 20px;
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

.detail-btn {
  margin-top: 20px;
  width: 100%;
}
</style>
