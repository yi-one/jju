<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">公告</div>
        <div class="muted">就业办发布的通知与公告，共 {{ total }} 条</div>
      </div>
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

    <div v-loading="loading" class="notice-list">
      <div v-for="item in notices" :key="item.id" class="page-card notice-item" @click="openDetail(item)">
        <div class="notice-head">
          <div class="notice-title">{{ item.title }}</div>
          <div class="muted">{{ item.published_at }}</div>
        </div>
        <div class="notice-summary">{{ item.summary }}</div>
        <div class="notice-foot muted">发布人：{{ item.publisher_name }}</div>
      </div>
      <el-empty v-if="!loading && notices.length === 0" description="暂无公告" />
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

    <el-dialog v-model="dialogVisible" :title="detail.title" width="680px">
      <div v-if="detail.id" class="detail-body">
        <div class="muted detail-meta">
          {{ detail.publisher_name }} · {{ detail.published_at }}
        </div>
        <div class="detail-content">{{ detail.content }}</div>
      </div>
      <template #footer>
        <el-button type="primary" @click="dialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { getNoticeDetail, getNotices } from '@/api/notice'

const loading = ref(false)
const notices = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 8
const keyword = ref('')

const dialogVisible = ref(false)
const detail = ref({})

async function load() {
  loading.value = true
  try {
    const data = await getNotices({
      page: page.value,
      page_size: pageSize,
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

async function openDetail(item) {
  try {
    detail.value = await getNoticeDetail(item.id)
    dialogVisible.value = true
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

.search {
  width: 300px;
}

.notice-item {
  margin-bottom: 12px;
  cursor: pointer;
  transition: box-shadow 0.2s;
}

.notice-item:hover {
  box-shadow: 0 8px 22px rgba(31, 75, 143, 0.12);
}

.notice-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: baseline;
}

.notice-title {
  font-size: 16px;
  font-weight: 600;
  color: #1f2d3d;
}

.notice-summary {
  margin: 8px 0;
  color: #435066;
  line-height: 1.8;
}

.notice-foot {
  font-size: 12px;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 8px;
}

.detail-meta {
  padding-bottom: 10px;
  border-bottom: 1px solid #ebeef5;
}

.detail-content {
  margin-top: 14px;
  line-height: 2;
  color: #3d4a5c;
  white-space: pre-wrap;
}
</style>
