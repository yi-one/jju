<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">邀请码管理</div>
        <div class="muted">共 {{ total }} 个邀请码；学生注册时需填写有效邀请码</div>
      </div>
      <div class="head-actions">
        <el-button @click="load">刷新</el-button>
        <el-button type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          批量生成
        </el-button>
      </div>
    </div>

    <div class="page-card list-card">
      <div class="filter-row">
        <el-radio-group v-model="status" size="small" @change="search">
          <el-radio-button label="">全部</el-radio-button>
          <el-radio-button label="active">可用</el-radio-button>
          <el-radio-button label="disabled">已停用</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="keyword"
          class="search"
          placeholder="搜索邀请码"
          clearable
          @keyup.enter="search"
          @clear="search"
        >
          <template #append>
            <el-button :icon="Search" @click="search" />
          </template>
        </el-input>
      </div>

      <el-table v-loading="loading" :data="codes" stripe empty-text="暂无邀请码">
        <el-table-column label="邀请码" width="150">
          <template #default="{ row }">
            <span class="code">{{ row.code }}</span>
            <el-button text type="primary" size="small" @click="copyText(row.code)">复制</el-button>
          </template>
        </el-table-column>
        <el-table-column label="批次" width="140" prop="batch_no" />
        <el-table-column label="有效期" width="170" prop="expire_at" />
        <el-table-column label="使用情况" width="150">
          <template #default="{ row }">
            <div>{{ row.used_count }} / {{ row.max_uses }}</div>
            <el-progress
              :percentage="Math.round((row.used_count / row.max_uses) * 100)"
              :stroke-width="6"
              :show-text="false"
              class="progress"
            />
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag disable-transitions :type="row.status === 'active' ? 'success' : 'info'" effect="light">
              {{ row.status_name }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="生成人" width="100">
          <template #default="{ row }">{{ row.created_by_name || '—' }}</template>
        </el-table-column>
        <el-table-column label="生成时间" width="170" prop="created_at" />
        <el-table-column label="操作" width="170" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="openUses(row)">使用记录</el-button>
            <el-button
              text
              :type="row.status === 'active' ? 'warning' : 'success'"
              @click="toggleStatus(row)"
            >
              {{ row.status === 'active' ? '停用' : '启用' }}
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

    <el-dialog v-model="createVisible" title="批量生成邀请码" width="480px">
      <el-form label-width="100px">
        <el-form-item label="批次名称" required>
          <el-input v-model="createForm.batch_no" maxlength="32" placeholder="如：BATCH2026002" />
        </el-form-item>
        <el-form-item label="生成数量" required>
          <el-input-number v-model="createForm.count" :min="1" :max="50" />
        </el-form-item>
        <el-form-item label="每码可用次数" required>
          <el-input-number v-model="createForm.max_uses" :min="1" :max="1000" />
        </el-form-item>
        <el-form-item label="有效期至" required>
          <el-date-picker
            v-model="createForm.expire_date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择日期"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitCreate">生成</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="resultVisible" title="邀请码生成成功" width="460px">
      <div v-if="createResult">
        <el-alert
          type="success"
          :closable="false"
          show-icon
          :title="`已生成 ${createResult.count} 个邀请码，批次 ${createResult.batch_no}`"
        />
        <div class="code-list">
          <el-tag v-for="code in createResult.codes" :key="code" class="code-tag" size="large">
            {{ code }}
          </el-tag>
        </div>
        <el-button class="copy-all" @click="copyText(createResult.codes.join('\n'))">复制全部</el-button>
      </div>
      <template #footer>
        <el-button type="primary" @click="resultVisible = false">知道了</el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="usesVisible" title="邀请码使用记录" size="520px">
      <div v-if="uses">
        <div class="uses-title">{{ uses.code }} · {{ uses.batch_no }}</div>
        <div class="muted">已使用 {{ uses.used_count }} / {{ uses.max_uses }} 次</div>
        <el-table :data="uses.list" stripe size="small" class="uses-table" empty-text="暂无使用记录">
          <el-table-column label="账号" prop="username" width="110" />
          <el-table-column label="姓名" prop="name" width="100" />
          <el-table-column label="学号" prop="student_no" width="130" />
          <el-table-column label="专业" prop="major" min-width="140" />
          <el-table-column label="使用时间" prop="used_at" width="170" />
        </el-table>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import {
  createInvitationCodes,
  getInvitationCodeUses,
  getInvitationCodes,
  updateInvitationCodeStatus,
} from '@/api/admin'

const loading = ref(false)
const creating = ref(false)
const codes = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const status = ref('')
const keyword = ref('')

const createVisible = ref(false)
const createForm = reactive({
  batch_no: 'BATCH2026002',
  count: 5,
  max_uses: 1,
  expire_date: '2027-12-31',
})

const resultVisible = ref(false)
const createResult = ref(null)

const usesVisible = ref(false)
const uses = ref(null)

async function load() {
  loading.value = true
  try {
    const data = await getInvitationCodes({
      page: page.value,
      page_size: pageSize,
      status: status.value || undefined,
      keyword: keyword.value || undefined,
    })
    codes.value = data.list || []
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
  createVisible.value = true
}

async function submitCreate() {
  if (!createForm.batch_no.trim()) {
    ElMessage.warning('请填写批次名称')
    return
  }
  if (!createForm.expire_date) {
    ElMessage.warning('请选择有效期')
    return
  }
  creating.value = true
  try {
    createResult.value = await createInvitationCodes({ ...createForm })
    createVisible.value = false
    resultVisible.value = true
    load()
  } catch {
    // 提示已统一处理
  } finally {
    creating.value = false
  }
}

async function toggleStatus(row) {
  const next = row.status === 'active' ? 'disabled' : 'active'
  try {
    await updateInvitationCodeStatus(row.id, next)
    ElMessage.success(next === 'active' ? '邀请码已启用' : '邀请码已停用')
    load()
  } catch {
    // 提示已统一处理
  }
}

async function openUses(row) {
  try {
    uses.value = await getInvitationCodeUses(row.id)
    usesVisible.value = true
  } catch {
    // 提示已统一处理
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('已复制')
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
  width: 240px;
  margin-left: auto;
}

.code {
  font-family: Consolas, monospace;
  font-weight: 600;
  color: #1f4b8f;
}

.progress {
  margin-top: 4px;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 18px;
}

.code-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 16px 0;
}

.code-tag {
  font-family: Consolas, monospace;
}

.copy-all {
  width: 100%;
}

.uses-title {
  font-size: 18px;
  font-weight: 700;
  margin-bottom: 6px;
}

.uses-table {
  margin-top: 16px;
}
</style>
