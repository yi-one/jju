<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">公告管理</div>
        <div class="muted">共 {{ total }} 条公告；已发布的公告所有角色可在「公告」页查看</div>
      </div>
      <div class="head-actions">
        <el-button @click="load">刷新</el-button>
        <el-button type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          发布公告
        </el-button>
      </div>
    </div>

    <div class="page-card list-card">
      <div class="filter-row">
        <el-radio-group v-model="status" size="small" @change="search">
          <el-radio-button label="">全部</el-radio-button>
          <el-radio-button label="published">已发布</el-radio-button>
          <el-radio-button label="offline">已下架</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="keyword"
          class="search"
          placeholder="搜索公告标题 / 内容"
          clearable
          @keyup.enter="search"
          @clear="search"
        >
          <template #append>
            <el-button :icon="Search" @click="search" />
          </template>
        </el-input>
      </div>

      <el-table v-loading="loading" :data="notices" stripe empty-text="暂无公告">
        <el-table-column label="标题" min-width="280">
          <template #default="{ row }">
            <div class="strong">{{ row.title }}</div>
            <div class="summary">{{ summarize(row.content) }}</div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag disable-transitions :type="row.status === 'published' ? 'success' : 'info'" effect="light">
              {{ row.status_name }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="发布人" width="100">
          <template #default="{ row }">{{ row.publisher_name }}</template>
        </el-table-column>
        <el-table-column label="发布时间" width="170">
          <template #default="{ row }">{{ row.published_at || '—' }}</template>
        </el-table-column>
        <el-table-column label="最近更新" width="170">
          <template #default="{ row }">{{ row.updated_at }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button
              text
              :type="row.status === 'published' ? 'warning' : 'success'"
              @click="toggleStatus(row)"
            >
              {{ row.status === 'published' ? '下架' : '发布' }}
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

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑公告' : '发布公告'" width="640px">
      <el-form label-width="80px">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" maxlength="120" show-word-limit />
        </el-form-item>
        <el-form-item label="内容" required>
          <el-input v-model="form.content" type="textarea" :rows="8" maxlength="5000" show-word-limit />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="form.status">
            <el-radio label="published">立即发布</el-radio>
            <el-radio label="offline">暂不发布</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import {
  createNotice,
  getAdminNotices,
  updateNotice,
  updateNoticeStatus,
} from '@/api/admin'

const loading = ref(false)
const saving = ref(false)
const notices = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const status = ref('')
const keyword = ref('')

const dialogVisible = ref(false)
const editingId = ref(0)
const form = reactive({ title: '', content: '', status: 'published' })

function summarize(content) {
  const text = (content || '').replace(/\s+/g, ' ')
  return text.length > 80 ? `${text.slice(0, 80)}…` : text
}

async function load() {
  loading.value = true
  try {
    const data = await getAdminNotices({
      page: page.value,
      page_size: pageSize,
      status: status.value || undefined,
      keyword: keyword.value || undefined,
    })
    notices.value = data.list || []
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

function openCreate() {
  editingId.value = 0
  Object.assign(form, { title: '', content: '', status: 'published' })
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  Object.assign(form, {
    title: row.title,
    content: row.content,
    status: row.status,
  })
  dialogVisible.value = true
}

async function submit() {
  if (!form.title.trim() || form.title.trim().length < 2) {
    ElMessage.warning('请填写公告标题（至少 2 个字）')
    return
  }
  if (!form.content.trim() || form.content.trim().length < 5) {
    ElMessage.warning('请填写公告内容（至少 5 个字）')
    return
  }
  saving.value = true
  try {
    if (editingId.value) {
      await updateNotice(editingId.value, { ...form })
      ElMessage.success('公告已更新')
    } else {
      await createNotice({ ...form })
      ElMessage.success('公告已保存')
    }
    dialogVisible.value = false
    load()
  } catch {
    // 提示已统一处理
  } finally {
    saving.value = false
  }
}

async function toggleStatus(row) {
  const next = row.status === 'published' ? 'offline' : 'published'
  try {
    await updateNoticeStatus(row.id, next)
    ElMessage.success(next === 'published' ? '公告已发布' : '公告已下架')
    load()
  } catch {
    // 提示已统一处理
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

.head-actions {
  display: flex;
  gap: 10px;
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

.summary {
  color: #8a94a6;
  font-size: 12px;
  margin-top: 4px;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 18px;
}
</style>
