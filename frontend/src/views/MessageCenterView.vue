<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">消息中心</div>
        <div class="muted">共 {{ total }} 条消息，未读 {{ unreadCount }} 条</div>
      </div>
      <div class="head-actions">
        <el-button :disabled="unreadCount === 0" @click="readAll">全部标记已读</el-button>
        <el-button @click="load">刷新</el-button>
      </div>
    </div>

    <div class="page-card list-card">
      <div class="filter-row">
        <el-radio-group v-model="tab" size="small" @change="search">
          <el-radio-button label="all">全部消息</el-radio-button>
          <el-radio-button label="unread">仅看未读</el-radio-button>
        </el-radio-group>
        <el-select v-model="type" class="type-select" clearable placeholder="全部类型" @change="search">
          <el-option label="审核通知" value="audit" />
          <el-option label="投递通知" value="application" />
          <el-option label="系统消息" value="system" />
        </el-select>
      </div>

      <div v-loading="loading" class="message-list">
        <div
          v-for="item in messages"
          :key="item.id"
          class="message-item"
          :class="{ unread: !item.is_read }"
        >
          <div class="message-head">
            <div class="message-title-row">
              <span v-if="!item.is_read" class="dot" />
              <el-tag disable-transitions :type="typeTag(item.type)" effect="plain" size="small">{{ item.type_name }}</el-tag>
              <span class="message-title">{{ item.title }}</span>
            </div>
            <div class="message-time">{{ item.created_at }}</div>
          </div>
          <div class="message-content">{{ item.content }}</div>
          <div class="message-actions">
            <span class="muted">{{ item.is_read ? `已读 ${item.read_at || ''}` : '未读' }}</span>
            <el-button v-if="!item.is_read" text type="primary" size="small" @click="markRead(item)">
              标记已读
            </el-button>
          </div>
        </div>
        <el-empty v-if="!loading && messages.length === 0" description="暂无消息" />
      </div>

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
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getMessages, markAllMessagesRead, markMessageRead } from '@/api/message'

const loading = ref(false)
const messages = ref([])
const total = ref(0)
const unreadCount = ref(0)
const page = ref(1)
const pageSize = 10
const tab = ref('all')
const type = ref('')

function typeTag(value) {
  return { audit: 'warning', application: 'primary', system: 'info' }[value] || 'info'
}

async function load() {
  loading.value = true
  try {
    const data = await getMessages({
      page: page.value,
      page_size: pageSize,
      unread_only: tab.value === 'unread',
      type: type.value || undefined,
    })
    messages.value = data.list || []
    total.value = data.total || 0
    unreadCount.value = data.unread_count || 0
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

async function markRead(item) {
  try {
    await markMessageRead(item.id)
    load()
  } catch {
    // 提示已统一处理
  }
}

async function readAll() {
  try {
    await markAllMessagesRead()
    ElMessage.success('全部消息已标记为已读')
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
  align-items: center;
  margin-bottom: 12px;
}

.type-select {
  width: 160px;
}

.message-list {
  min-height: 120px;
}

.message-item {
  border: 1px solid #ebeef5;
  border-left: 4px solid #dcdfe6;
  border-radius: 10px;
  padding: 14px 16px;
  margin-bottom: 12px;
  background: #fff;
}

.message-item.unread {
  border-left-color: #2f6fd0;
  background: #f8fbff;
}

.message-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.message-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #2f6fd0;
  display: inline-block;
}

.message-title {
  font-weight: 600;
  color: #1f2d3d;
}

.message-time {
  color: #8a94a6;
  font-size: 12px;
  white-space: nowrap;
}

.message-content {
  margin-top: 8px;
  color: #435066;
  line-height: 1.8;
  white-space: pre-wrap;
}

.message-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 18px;
}
</style>
