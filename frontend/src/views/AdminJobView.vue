<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">岗位审核</div>
        <div class="muted">共 {{ total }} 个岗位；审核通过后岗位才会出现在学生端</div>
      </div>
      <el-button @click="load">刷新</el-button>
    </div>

    <div class="page-card list-card">
      <div class="filter-row">
        <el-radio-group v-model="auditStatus" size="small" @change="search">
          <el-radio-button label="">全部</el-radio-button>
          <el-radio-button label="pending">待审核</el-radio-button>
          <el-radio-button label="approved">已通过</el-radio-button>
          <el-radio-button label="rejected">已驳回</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="keyword"
          class="search"
          placeholder="搜索岗位 / 企业 / 方向 / 城市"
          clearable
          @keyup.enter="search"
          @clear="search"
        >
          <template #append>
            <el-button :icon="Search" @click="search" />
          </template>
        </el-input>
      </div>

      <el-table v-loading="loading" :data="jobs" stripe empty-text="暂无岗位">
        <el-table-column label="岗位" min-width="220">
          <template #default="{ row }">
            <div class="strong">{{ row.title }}</div>
            <div class="muted">{{ row.job_type_name }} · {{ row.direction }} · {{ row.city }}</div>
            <div v-if="row.audit_status === 'rejected' && row.audit_remark" class="reject-reason">
              驳回原因：{{ row.audit_remark }}
            </div>
          </template>
        </el-table-column>
        <el-table-column label="企业" min-width="180">
          <template #default="{ row }">{{ row.enterprise_name }}</template>
        </el-table-column>
        <el-table-column label="薪资" width="110">
          <template #default="{ row }"><span class="salary">{{ row.salary_text }}</span></template>
        </el-table-column>
        <el-table-column label="投递" width="70" align="center">
          <template #default="{ row }">{{ row.application_count ?? 0 }}</template>
        </el-table-column>
        <el-table-column label="审核状态" width="100">
          <template #default="{ row }">
            <el-tag disable-transitions :type="auditTag(row.audit_status)" effect="light">{{ row.audit_status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="上下架" width="85">
          <template #default="{ row }">
            <el-tag disable-transitions :type="row.status === 'on' ? 'success' : 'info'" effect="plain">{{ row.status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="提交时间" width="170">
          <template #default="{ row }">{{ row.created_at }}</template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="openAudit(row)">
              {{ row.audit_status === 'pending' ? '审核' : '查看 / 复审' }}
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

    <el-dialog v-model="dialogVisible" title="岗位审核" width="680px">
      <div v-if="current">
        <div class="dialog-title">{{ current.title }}</div>
        <div class="muted">{{ current.enterprise_name }} · {{ current.job_type_name }} · {{ current.direction }} · {{ current.city }}</div>

        <el-descriptions :column="2" border size="small" class="desc">
          <el-descriptions-item label="薪资">{{ current.salary_text }}</el-descriptions-item>
          <el-descriptions-item label="学历">{{ current.education || '不限' }}</el-descriptions-item>
          <el-descriptions-item label="审核状态">
            <el-tag disable-transitions :type="auditTag(current.audit_status)" effect="light">{{ current.audit_status_name }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="上下架">{{ current.status_name }}</el-descriptions-item>
          <el-descriptions-item label="提交时间">{{ current.created_at }}</el-descriptions-item>
          <el-descriptions-item label="上次审核">{{ current.audited_at || '—' }}</el-descriptions-item>
        </el-descriptions>

        <div class="section-title block-title">岗位职责</div>
        <p class="paragraph">{{ current.responsibility }}</p>
        <div class="section-title block-title">任职要求</div>
        <p class="paragraph">{{ current.requirement }}</p>

        <el-form class="audit-form" label-width="80px">
          <el-form-item label="审核结果">
            <el-radio-group v-model="action">
              <el-radio label="approve">通过</el-radio>
              <el-radio label="reject">驳回</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="审核意见">
            <el-input
              v-model="remark"
              type="textarea"
              :rows="3"
              maxlength="255"
              show-word-limit
              :placeholder="action === 'reject' ? '驳回时必须填写原因，会通知企业' : '可选，填写通过备注'"
            />
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitAudit">提交审核</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { auditJob, getAdminJobs } from '@/api/admin'

const loading = ref(false)
const submitting = ref(false)
const jobs = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const auditStatus = ref('pending')
const keyword = ref('')

const dialogVisible = ref(false)
const current = ref(null)
const action = ref('approve')
const remark = ref('')

function auditTag(value) {
  return { pending: 'warning', approved: 'success', rejected: 'danger' }[value] || 'info'
}

async function load() {
  loading.value = true
  try {
    const data = await getAdminJobs({
      page: page.value,
      page_size: pageSize,
      audit_status: auditStatus.value || undefined,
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

function search() {
  page.value = 1
  load()
}

function handlePage(value) {
  page.value = value
  load()
}

function openAudit(row) {
  current.value = row
  action.value = 'approve'
  remark.value = ''
  dialogVisible.value = true
}

async function submitAudit() {
  if (action.value === 'reject' && !remark.value.trim()) {
    ElMessage.warning('驳回时必须填写原因')
    return
  }
  submitting.value = true
  try {
    await auditJob(current.value.id, {
      action: action.value,
      remark: remark.value || undefined,
    })
    ElMessage.success(action.value === 'approve' ? '岗位审核已通过' : '岗位审核已驳回')
    dialogVisible.value = false
    load()
  } catch {
    // 提示已统一处理
  } finally {
    submitting.value = false
  }
}

onMounted(load)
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

.search {
  width: 300px;
  margin-left: auto;
}

.strong {
  font-weight: 600;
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

.dialog-title {
  font-size: 19px;
  font-weight: 700;
  margin-bottom: 6px;
}

.desc {
  margin-top: 14px;
}

.block-title {
  margin-top: 18px;
}

.paragraph {
  margin: 0;
  line-height: 1.9;
  color: #3d4a5c;
  white-space: pre-wrap;
}

.audit-form {
  margin-top: 18px;
}
</style>
