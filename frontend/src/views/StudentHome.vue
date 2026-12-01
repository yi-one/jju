<template>
  <div>
    <div class="page-card welcome">
      <div>
        <div class="hello">你好，{{ data.name || userStore.displayName }}</div>
        <div class="muted">
          {{ data.college || '计算机与大数据科学学院' }} · {{ data.major || '专业待完善' }} · 学号
          {{ data.student_no || '—' }}
        </div>
      </div>
      <el-tag type="success" effect="dark" round>学生账号</el-tag>
    </div>

    <el-row :gutter="16" class="stat-row">
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/jobs')">
          <div class="stat-label">在招岗位</div>
          <div class="stat-value">{{ data.job_count ?? 0 }}</div>
          <div class="muted">浏览、筛选与投递</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/student/favorites')">
          <div class="stat-label">我的收藏</div>
          <div class="stat-value">{{ data.favorite_count ?? 0 }}</div>
          <div class="muted">收藏的岗位</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/student/applications')">
          <div class="stat-label">我的投递</div>
          <div class="stat-value">{{ data.application_count ?? 0 }}</div>
          <div class="muted">查看投递状态</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/student/applications')">
          <div class="stat-label">面试中</div>
          <div class="stat-value warn">{{ data.interviewing_count ?? 0 }}</div>
          <div class="muted">待跟进的企业邀约</div>
        </div>
      </el-col>
    </el-row>

    <div class="page-card quick-card">
      <div class="section-title">求职快捷入口</div>
      <div class="quick-buttons">
        <el-button type="primary" @click="router.push('/jobs')">
          <el-icon><Briefcase /></el-icon>
          浏览岗位
        </el-button>
        <el-button @click="router.push('/student/favorites')">
          <el-icon><Star /></el-icon>
          我的收藏
        </el-button>
        <el-button @click="router.push('/student/applications')">
          <el-icon><Tickets /></el-icon>
          我的投递
        </el-button>
        <el-button @click="router.push('/student/profile')">
          <el-icon><Document /></el-icon>
          简历与意向
        </el-button>
        <el-button @click="router.push('/analytics')">
          <el-icon><DataAnalysis /></el-icon>
          数据大屏
        </el-button>
        <el-button @click="router.push('/messages')">
          <el-icon><ChatDotRound /></el-icon>
          消息中心
        </el-button>
      </div>
      <div class="muted tip">投递前请先完善简历与求职意向；企业处理投递后会通过站内消息通知你。</div>
    </div>

    <div class="page-card rec-card">
      <div class="rec-head">
        <div>
          <div class="section-title">为你推荐</div>
          <div class="muted">{{ recHint }}</div>
        </div>
        <div class="rec-actions">
          <el-tag v-for="item in recBasis" :key="item" size="small" effect="plain" type="info">
            {{ item }}
          </el-tag>
          <el-button text type="primary" @click="router.push('/jobs')">查看全部岗位</el-button>
        </div>
      </div>
      <div v-loading="recLoading" class="rec-list">
        <JobCard
          v-for="job in recommendations"
          :key="job.id"
          :job="job"
          @open="goDetail"
          @toggle-favorite="toggleFavorite"
        />
        <el-empty
          v-if="!recLoading && !recommendations.length"
          description="暂无推荐岗位，先去看看全部岗位"
          :image-size="70"
        />
      </div>
    </div>

    <div class="page-card roadmap">
      <div class="section-title">当前版本进度（V5 完善与部署）</div>
      <el-steps :active="6" finish-status="success" align-center>
        <el-step title="V0 设计定稿" description="架构 / ER / 接口 / 页面清单" />
        <el-step title="V1 登录与权限" description="注册登录、角色权限、IP 白名单" />
        <el-step title="V2 岗位闭环" description="浏览、筛选、收藏、投递、记录" />
        <el-step title="V3 企业与管理" description="发岗、审核、状态流转、消息" />
        <el-step title="V4 数据大屏" description="统计图表与技能词云" />
        <el-step title="V5 完善与部署" description="附件简历、岗位推荐、安全检查、服务器部署" />
      </el-steps>
      <div class="muted tip">V5 已上线附件简历与规则推荐，并完成安全检查与部署配置。</div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store/user'
import { studentOverview } from '@/api/auth'
import { getRecommendations } from '@/api/student'
import { addFavorite, removeFavorite } from '@/api/jobs'
import JobCard from '@/components/JobCard.vue'

const router = useRouter()
const userStore = useUserStore()
const data = ref({})
const recommendations = ref([])
const recBasis = ref([])
const recHint = ref('按求职意向为你匹配岗位')
const recLoading = ref(false)

async function loadRecommendations() {
  recLoading.value = true
  try {
    const result = await getRecommendations(6)
    recommendations.value = result.items || []
    recBasis.value = result.basis || []
    recHint.value = result.hint || '按求职意向为你匹配岗位'
  } catch {
    // 提示已统一处理
  } finally {
    recLoading.value = false
  }
}

function goDetail(job) {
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
  try {
    data.value = await studentOverview()
  } catch {
    // 提示已统一处理
  }
  loadRecommendations()
})
</script>

<style scoped>
.welcome {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.hello {
  font-size: 20px;
  font-weight: 600;
  margin-bottom: 6px;
}

.stat-row {
  margin: 16px 0;
}

.stat {
  text-align: center;
}

.clickable {
  cursor: pointer;
  transition: box-shadow 0.2s, transform 0.2s;
}

.clickable:hover {
  box-shadow: 0 8px 22px rgba(31, 75, 143, 0.12);
  transform: translateY(-2px);
}

.stat-label {
  color: #606c80;
  font-size: 13px;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #1f4b8f;
  margin: 6px 0;
}

.warn {
  color: #e6a23c;
}

.quick-card {
  margin-bottom: 16px;
}

.rec-card {
  margin-bottom: 16px;
}

.rec-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}

.rec-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.rec-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 60px;
}

.quick-buttons {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.roadmap {
  padding-bottom: 24px;
}

.tip {
  text-align: center;
  margin-top: 10px;
}
</style>
