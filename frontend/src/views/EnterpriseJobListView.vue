<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">岗位管理</div>
        <div class="muted">共 {{ total }} 个岗位；新发布或修改后的岗位需就业办审核通过才会对学生展示</div>
      </div>
      <div class="head-actions">
        <el-button @click="loadJobs">刷新</el-button>
        <el-tooltip :disabled="canPublish" content="企业资料审核通过后才能发布岗位" placement="top">
          <span>
            <el-button type="primary" :disabled="!canPublish" @click="router.push('/enterprise/jobs/new')">
              <el-icon><Plus /></el-icon>
              发布岗位
            </el-button>
          </span>
        </el-tooltip>
      </div>
    </div>

    <el-alert
      v-if="profile.audit_status === 'pending'"
      class="page-card"
      type="warning"
      :closable="false"
      show-icon
      title="企业资料待审核"
      description="审核通过后即可发布岗位，请耐心等待就业办处理。"
    />
    <el-alert
      v-else-if="profile.audit_status === 'rejected'"
      class="page-card"
      type="error"
      :closable="false"
      show-icon
      title="企业资料被驳回"
      :description="profile.audit_remark || '请先到「企业资料」修改并重新提交'"
    />

    <div class="page-card list-card">
      <div class="filter-row">
        <el-radio-group v-model="auditStatus" size="small" @change="search">
          <el-radio-button label="">全部审核状态</el-radio-button>
          <el-radio-button label="pending">待审核</el-radio-button>
          <el-radio-button label="approved">已通过</el-radio-button>
          <el-radio-button label="rejected">已驳回</el-radio-button>
        </el-radio-group>
        <el-radio-group v-model="publishStatus" size="small" @change="search">
          <el-radio-button label="">全部上下架</el-radio-button>
          <el-radio-button label="on">已上架</el-radio-button>
          <el-radio-button label="off">已下架</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="keyword"
          class="search"
          placeholder="搜索岗位名称 / 方向 / 城市"
          clearable
          @keyup.enter="search"
          @clear="search"
        >
          <template #append>
            <el-button :icon="Search" @click="search" />
          </template>
        </el-input>
      </div>

      <el-table v-loading="loading" :data="jobs" stripe empty-text="暂无岗位，点击右上角发布第一个岗位">
        <el-table-column label="岗位" min-width="240">
          <template #default="{ row }">
            <div class="job-title">{{ row.title }}</div>
            <div class="muted">{{ row.job_type_name }} · {{ row.direction }} · {{ row.city }}</div>
            <div v-if="row.audit_status === 'rejected' && row.audit_remark" class="reject-reason">
              驳回原因：{{ row.audit_remark }}
            </div>
          </template>
        </el-table-column>
        <el-table-column label="薪资" width="110">
          <template #default="{ row }"><span class="salary">{{ row.salary_text }}</span></template>
        </el-table-column>
        <el-table-column label="学历" width="80">
          <template #default="{ row }">{{ row.education || '不限' }}</template>
        </el-table-column>
        <el-table-column label="投递" width="80" align="center">
          <template #default="{ row }">
            <el-button text type="primary" @click="router.push({ path: '/enterprise/applications', query: { job_id: row.id } })">
              {{ row.application_count ?? 0 }}
            </el-button>
          </template>
        </el-table-column>
        <el-table-column label="审核状态" width="110">
          <template #default="{ row }">
            <el-tag disable-transitions :type="auditTag(row.audit_status)" effect="light">{{ row.audit_status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="上下架" width="90">
          <template #default="{ row }">
            <el-tag disable-transitions :type="row.status === 'on' ? 'success' : 'info'" effect="plain">
              {{ row.status_name }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="170">
          <template #default="{ row }">{{ row.updated_at }}</template>
        </el-table-column>
        <el-table-column label="操作" width="170" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="router.push(`/enterprise/jobs/${row.id}/edit`)">
              {{ row.audit_status === 'rejected' ? '修改重提' : '编辑' }}
            </el-button>
            <el-button
              text
              :type="row.status === 'on' ? 'warning' : 'success'"
              :disabled="row.status === 'off' && row.audit_status !== 'approved'"
              @click="toggleStatus(row)"
            >
              {{ row.status === 'on' ? '下架' : '上架' }}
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
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import {
  getEnterpriseJobs,
  getEnterpriseProfile,
  updateEnterpriseJobStatus,
} from '@/api/enterprise'

const router = useRouter()

const loading = ref(false)
const jobs = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const auditStatus = ref('')
const publishStatus = ref('')
const keyword = ref('')
const profile = ref({})

const canPublish = computed(() => profile.value.audit_status === 'approved')

function auditTag(value) {
  return { pending: 'warning', approved: 'success', rejected: 'danger' }[value] || 'info'
}

async function loadJobs() {
  loading.value = true
  try {
    const data = await getEnterpriseJobs({
      page: page.value,
      page_size: pageSize,
      audit_status: auditStatus.value || undefined,
      status: publishStatus.value || undefined,
      keyword: keyword.value || undefined,
    })
    jobs.value = data.list || []
    total.value = data.total || 0
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
  }
}

async function loadProfile() {
  try {
    profile.value = await getEnterpriseProfile()
  } catch {
    // 提示已统一处理
  }
}

function search() {
  page.value = 1
  loadJobs()
}

function handlePage(value) {
  page.value = value
  loadJobs()
}

async function toggleStatus(row) {
  const next = row.status === 'on' ? 'off' : 'on'
  try {
    await ElMessageBox.confirm(
      next === 'off'
        ? `下架后学生端将无法看到「${row.title}」，确定下架吗？`
        : `确定重新上架「${row.title}」吗？`,
      next === 'off' ? '下架岗位' : '上架岗位',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' },
    )
  } catch {
    return
  }
  try {
    await updateEnterpriseJobStatus(row.id, next)
    ElMessage.success(next === 'on' ? '岗位已上架' : '岗位已下架')
    loadJobs()
  } catch {
    // 提示已统一处理
  }
}

onMounted(() => {
  loadProfile()
  loadJobs()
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
  align-items: center;
  gap: 10px;
}

.list-card {
  margin-top: 16px;
  padding-top: 16px;
}

.filter-row {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  align-items: center;
  margin-bottom: 14px;
}

.search {
  width: 260px;
  margin-left: auto;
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

.reject-reason {
  margin-top: 6px;
  font-size: 12px;
  color: #f56c6c;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 18px;
}
</style>
