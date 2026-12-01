<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">企业审核</div>
        <div class="muted">共 {{ total }} 家企业；审核结果会自动通知企业账号</div>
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
          placeholder="搜索企业名称 / 账号 / 联系人"
          clearable
          @keyup.enter="search"
          @clear="search"
        >
          <template #append>
            <el-button :icon="Search" @click="search" />
          </template>
        </el-input>
      </div>

      <el-table v-loading="loading" :data="enterprises" stripe empty-text="暂无企业">
        <el-table-column label="企业" min-width="240">
          <template #default="{ row }">
            <div class="strong">{{ row.name }}</div>
            <div class="muted">{{ row.industry || '行业未填' }} · {{ row.scale || '规模未填' }}</div>
            <div v-if="row.audit_status === 'rejected' && row.audit_remark" class="reject-reason">
              驳回原因：{{ row.audit_remark }}
            </div>
          </template>
        </el-table-column>
        <el-table-column label="账号 / 联系人" min-width="170">
          <template #default="{ row }">
            <div>{{ row.account?.username }}</div>
            <div class="muted">{{ row.contact_person || '—' }} · {{ row.contact_phone || '—' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="岗位 / 投递" width="110" align="center">
          <template #default="{ row }">
            <div>{{ row.job_count ?? 0 }} 个岗位</div>
            <div class="muted">{{ row.application_count ?? 0 }} 条投递</div>
          </template>
        </el-table-column>
        <el-table-column label="审核状态" width="100">
          <template #default="{ row }">
            <el-tag disable-transitions :type="auditTag(row.audit_status)" effect="light">{{ row.audit_status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="注册时间" width="170">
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

    <el-dialog v-model="dialogVisible" title="企业资质审核" width="640px">
      <div v-if="current" class="dialog-body">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="企业名称" :span="2">{{ current.name }}</el-descriptions-item>
          <el-descriptions-item label="统一社会信用代码">{{ current.credit_code || '—' }}</el-descriptions-item>
          <el-descriptions-item label="所属行业">{{ current.industry || '—' }}</el-descriptions-item>
          <el-descriptions-item label="企业规模">{{ current.scale || '—' }}</el-descriptions-item>
          <el-descriptions-item label="登录账号">{{ current.account?.username }}</el-descriptions-item>
          <el-descriptions-item label="联系人">{{ current.contact_person || '—' }}</el-descriptions-item>
          <el-descriptions-item label="联系电话">{{ current.contact_phone || '—' }}</el-descriptions-item>
          <el-descriptions-item label="当前状态">
            <el-tag disable-transitions :type="auditTag(current.audit_status)" effect="light">{{ current.audit_status_name }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="上次审核">{{ current.audited_at || '—' }}</el-descriptions-item>
          <el-descriptions-item label="企业简介" :span="2">
            <div class="intro">{{ current.intro || '企业未填写简介' }}</div>
          </el-descriptions-item>
        </el-descriptions>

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
import { auditEnterprise, getAdminEnterprises } from '@/api/admin'

const loading = ref(false)
const submitting = ref(false)
const enterprises = ref([])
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
    const data = await getAdminEnterprises({
      page: page.value,
      page_size: pageSize,
      audit_status: auditStatus.value || undefined,
      keyword: keyword.value || undefined,
    })
    enterprises.value = data.list || []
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
    await auditEnterprise(current.value.id, {
      action: action.value,
      remark: remark.value || undefined,
    })
    ElMessage.success(action.value === 'approve' ? '企业审核已通过' : '企业审核已驳回')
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
  width: 280px;
  margin-left: auto;
}

.strong {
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

.intro {
  white-space: pre-wrap;
  line-height: 1.8;
}

.audit-form {
  margin-top: 18px;
}
</style>
