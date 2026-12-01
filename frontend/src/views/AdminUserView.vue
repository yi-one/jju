<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">用户管理</div>
        <div class="muted">共 {{ total }} 个账号；禁用后该账号已签发的登录凭证会立即失效</div>
      </div>
      <el-button @click="load">刷新</el-button>
    </div>

    <div class="page-card list-card">
      <div class="filter-row">
        <el-select v-model="role" class="role-select" clearable placeholder="全部角色" @change="search">
          <el-option label="学生" value="student" />
          <el-option label="企业" value="enterprise" />
          <el-option label="管理员" value="admin" />
        </el-select>
        <el-radio-group v-model="status" size="small" @change="search">
          <el-radio-button label="">全部状态</el-radio-button>
          <el-radio-button label="active">正常</el-radio-button>
          <el-radio-button label="disabled">已禁用</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="keyword"
          class="search"
          placeholder="搜索账号 / 姓名 / 学号 / 企业"
          clearable
          @keyup.enter="search"
          @clear="search"
        >
          <template #append>
            <el-button :icon="Search" @click="search" />
          </template>
        </el-input>
      </div>

      <el-table v-loading="loading" :data="users" stripe empty-text="暂无用户">
        <el-table-column label="账号" width="130">
          <template #default="{ row }">{{ row.username }}</template>
        </el-table-column>
        <el-table-column label="姓名 / 企业" min-width="190">
          <template #default="{ row }">
            <div class="strong">{{ row.display_name }}</div>
            <div class="muted">
              {{ row.student_no || row.enterprise_name || '—' }}
              <span v-if="row.major"> · {{ row.major }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="角色" width="90">
          <template #default="{ row }">
            <el-tag disable-transitions :type="roleTag(row.role)" effect="plain">{{ row.role_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="联系方式" min-width="180">
          <template #default="{ row }">
            <div>{{ row.phone || '—' }}</div>
            <div class="muted">{{ row.email || '—' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag disable-transitions :type="row.status === 'active' ? 'success' : 'danger'" effect="light">
              {{ row.status_name }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="注册时间" width="170">
          <template #default="{ row }">{{ row.created_at }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button
              text
              :type="row.status === 'active' ? 'danger' : 'success'"
              :disabled="row.role === 'admin'"
              @click="toggleStatus(row)"
            >
              {{ row.status === 'active' ? '禁用' : '启用' }}
            </el-button>
            <el-button text type="primary" :disabled="row.role === 'admin'" @click="resetPassword(row)">
              重置密码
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

    <el-dialog v-model="resultVisible" title="密码已重置" width="420px">
      <div v-if="resetResult">
        <el-alert
          type="success"
          :closable="false"
          show-icon
          title="请将临时密码告知用户，并提醒尽快修改"
        />
        <el-descriptions :column="1" border size="small" class="reset-desc">
          <el-descriptions-item label="登录账号">{{ resetResult.username }}</el-descriptions-item>
          <el-descriptions-item label="临时密码">
            <span class="temp-password">{{ resetResult.temp_password }}</span>
            <el-button text type="primary" @click="copyPassword">复制</el-button>
          </el-descriptions-item>
        </el-descriptions>
      </div>
      <template #footer>
        <el-button type="primary" @click="resultVisible = false">知道了</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { getAdminUsers, resetUserPassword, updateUserStatus } from '@/api/admin'

const loading = ref(false)
const users = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const role = ref('')
const status = ref('')
const keyword = ref('')

const resultVisible = ref(false)
const resetResult = ref(null)

function roleTag(value) {
  return { student: 'primary', enterprise: 'warning', admin: 'danger' }[value] || 'info'
}

async function load() {
  loading.value = true
  try {
    const data = await getAdminUsers({
      page: page.value,
      page_size: pageSize,
      role: role.value || undefined,
      status: status.value || undefined,
      keyword: keyword.value || undefined,
    })
    users.value = data.list || []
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

async function toggleStatus(row) {
  const next = row.status === 'active' ? 'disabled' : 'active'
  try {
    await ElMessageBox.confirm(
      next === 'disabled'
        ? `禁用后「${row.username}」将无法登录，确定继续吗？`
        : `确定恢复「${row.username}」的账号吗？`,
      next === 'disabled' ? '禁用账号' : '启用账号',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' },
    )
  } catch {
    return
  }
  try {
    await updateUserStatus(row.id, next)
    ElMessage.success(next === 'active' ? '账号已启用' : '账号已禁用')
    load()
  } catch {
    // 提示已统一处理
  }
}

async function resetPassword(row) {
  try {
    await ElMessageBox.confirm(
      `确定将「${row.username}」的密码重置为默认密码 123456 吗？`,
      '重置密码',
      { confirmButtonText: '重置', cancelButtonText: '取消', type: 'warning' },
    )
  } catch {
    return
  }
  try {
    resetResult.value = await resetUserPassword(row.id)
    resultVisible.value = true
  } catch {
    // 提示已统一处理
  }
}

async function copyPassword() {
  if (!resetResult.value) return
  try {
    await navigator.clipboard.writeText(resetResult.value.temp_password)
    ElMessage.success('临时密码已复制')
  } catch {
    ElMessage.warning('复制失败，请手动选择复制')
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

.role-select {
  width: 150px;
}

.search {
  width: 280px;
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

.reset-desc {
  margin-top: 16px;
}

.temp-password {
  font-size: 18px;
  font-weight: 700;
  color: #e6532f;
  letter-spacing: 1px;
}
</style>
