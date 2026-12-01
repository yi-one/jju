<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">我的收藏</div>
        <div class="muted">共收藏 {{ total }} 个岗位，收藏状态与岗位列表、详情页同步</div>
      </div>
      <el-button type="primary" plain @click="router.push('/jobs')">
        <el-icon><Search /></el-icon>
        去发现更多岗位
      </el-button>
    </div>

    <div v-loading="loading" class="job-list">
      <JobCard
        v-for="job in favorites"
        :key="job.id"
        :job="job"
        @open="openJob"
        @toggle-favorite="removeJob"
      />
      <el-empty v-if="!loading && favorites.length === 0" description="还没有收藏任何岗位">
        <el-button type="primary" @click="router.push('/jobs')">去岗位列表看看</el-button>
      </el-empty>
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
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getFavorites, removeFavorite } from '@/api/jobs'
import JobCard from '@/components/JobCard.vue'

const router = useRouter()
const loading = ref(false)
const favorites = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 8

async function loadFavorites() {
  loading.value = true
  try {
    const data = await getFavorites({ page: page.value, page_size: pageSize })
    favorites.value = data.list || []
    total.value = data.total || 0
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
  }
}

function handlePage(value) {
  page.value = value
  loadFavorites()
}

function openJob(job) {
  router.push(`/jobs/${job.id}`)
}

async function removeJob(job) {
  try {
    await removeFavorite(job.id)
    favorites.value = favorites.value.filter((item) => item.id !== job.id)
    total.value = Math.max(0, total.value - 1)
    ElMessage.success('已取消收藏')
    if (favorites.value.length === 0 && page.value > 1) {
      page.value -= 1
      loadFavorites()
    }
  } catch {
    // 提示已统一处理
  }
}

onMounted(loadFavorites)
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

.job-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 180px;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>
