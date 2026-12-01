<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">岗位浏览</div>
        <div class="muted">共 {{ total }} 个在招岗位 · 岗位与企业信息均为脱敏演示数据</div>
      </div>
      <el-button type="primary" plain @click="router.push('/student/profile')">
        <el-icon><Document /></el-icon>
        完善简历与意向
      </el-button>
    </div>

    <div class="page-card filter-card">
      <el-form :inline="true" class="filter-form" @submit.prevent="search">
        <el-form-item label="关键词">
          <el-input
            v-model.trim="filters.keyword"
            placeholder="岗位 / 技能关键词"
            clearable
            style="width: 190px"
            @keyup.enter="search"
          />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="filters.job_type" clearable placeholder="全部" style="width: 104px">
            <el-option v-for="item in jobTypes" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="方向">
          <el-select v-model="filters.direction" clearable placeholder="全部" style="width: 128px">
            <el-option v-for="item in directions" :key="item.id" :label="item.name" :value="item.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="城市">
          <el-select v-model="filters.city" clearable placeholder="全部" style="width: 104px">
            <el-option v-for="city in cities" :key="city" :label="city" :value="city" />
          </el-select>
        </el-form-item>
        <el-form-item label="薪资">
          <el-select v-model="filters.salary_range" clearable placeholder="不限" style="width: 130px">
            <el-option v-for="item in salaryRanges" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="学历">
          <el-select v-model="filters.education" clearable placeholder="不限" style="width: 100px">
            <el-option v-for="item in educations" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item class="filter-actions">
          <el-button type="primary" @click="search">
            <el-icon><Search /></el-icon>
            筛选
          </el-button>
          <el-button @click="reset">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="toolbar">
      <span class="muted">共 {{ total }} 条结果</span>
      <el-radio-group v-model="sort" size="small" @change="search">
        <el-radio-button label="latest">最新发布</el-radio-button>
        <el-radio-button label="salary">薪资优先</el-radio-button>
        <el-radio-button label="hot">热门岗位</el-radio-button>
      </el-radio-group>
    </div>

    <div v-loading="loading" class="job-list">
      <JobCard
        v-for="job in jobs"
        :key="job.id"
        :job="job"
        @open="openJob"
        @toggle-favorite="toggleFavorite"
      />
      <el-empty v-if="!loading && jobs.length === 0" description="没有找到符合条件的岗位">
        <el-button type="primary" plain @click="reset">清空筛选条件</el-button>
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
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getDirections } from '@/api/auth'
import { addFavorite, getJobs, removeFavorite } from '@/api/jobs'
import JobCard from '@/components/JobCard.vue'

const router = useRouter()

const jobTypes = [
  { label: '实习', value: 'internship' },
  { label: '校招', value: 'campus' },
  { label: '社招', value: 'social' },
]
const cities = ['九江', '南昌', '赣州', '上饶', '宜春', '抚州', '吉安', '景德镇']
const educations = ['大专', '本科', '硕士']
const salaryRanges = [
  { label: '3K 以下', value: '0-3000' },
  { label: '3K-5K', value: '3000-5000' },
  { label: '5K-8K', value: '5000-8000' },
  { label: '8K-12K', value: '8000-12000' },
  { label: '12K 以上', value: '12000-' },
]

const loading = ref(false)
const jobs = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 8
const sort = ref('latest')
const directions = ref([])

const filters = reactive({
  keyword: '',
  job_type: '',
  direction: '',
  city: '',
  salary_range: '',
  education: '',
})

function buildParams() {
  const [salaryMin, salaryMax] = filters.salary_range
    ? filters.salary_range.split('-')
    : ['', '']
  const params = {
    page: page.value,
    page_size: pageSize,
    sort: sort.value,
    keyword: filters.keyword || undefined,
    job_type: filters.job_type || undefined,
    direction: filters.direction || undefined,
    city: filters.city || undefined,
    education: filters.education || undefined,
    salary_min: salaryMin || undefined,
    salary_max: salaryMax || undefined,
  }
  return params
}

async function loadJobs() {
  loading.value = true
  try {
    const data = await getJobs(buildParams())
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
  loadJobs()
}

function reset() {
  Object.assign(filters, {
    keyword: '',
    job_type: '',
    direction: '',
    city: '',
    salary_range: '',
    education: '',
  })
  sort.value = 'latest'
  page.value = 1
  loadJobs()
}

function handlePage(value) {
  page.value = value
  loadJobs()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function openJob(job) {
  router.push(`/jobs/${job.id}`)
}

async function toggleFavorite(job) {
  try {
    if (job.is_favorite) {
      await removeFavorite(job.id)
      job.is_favorite = false
      ElMessage.success('已取消收藏')
    } else {
      await addFavorite(job.id)
      job.is_favorite = true
      ElMessage.success('收藏成功')
    }
  } catch {
    // 提示已统一处理
  }
}

onMounted(async () => {
  loadJobs()
  try {
    directions.value = await getDirections()
  } catch {
    // 字典失败不影响主流程
  }
})
</script>

<style scoped>
.page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 6px;
}

.filter-card {
  margin-top: 16px;
  padding-bottom: 4px;
}

.filter-form :deep(.el-form-item) {
  margin-bottom: 16px;
  margin-right: 18px;
}

.filter-actions {
  margin-right: 0;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 16px 2px 10px;
}

.job-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 200px;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>
