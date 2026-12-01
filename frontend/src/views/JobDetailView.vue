<template>
  <div>
    <div class="back-line">
      <el-button text @click="router.back()">
        <el-icon><ArrowLeft /></el-icon>
        返回
      </el-button>
    </div>

    <div v-if="loading" v-loading="loading" class="page-card loading-box" />

    <el-result v-else-if="!job" icon="warning" title="岗位不存在或已下架">
      <template #extra>
        <el-button type="primary" @click="router.push('/jobs')">返回岗位列表</el-button>
      </template>
    </el-result>

    <template v-else>
      <div class="page-card head-card">
        <div class="head-top">
          <div class="head-info">
            <div class="title-row">
              <h2>{{ job.title }}</h2>
              <span class="salary">{{ job.salary_text }}</span>
            </div>
            <div class="tags">
              <el-tag size="small" :type="jobTypeTag" effect="light">{{ job.job_type_name }}</el-tag>
              <el-tag v-if="job.direction" size="small" effect="plain" type="info">{{ job.direction }}</el-tag>
              <el-tag v-if="job.city" size="small" effect="plain" type="info">{{ job.city }}</el-tag>
              <el-tag v-if="job.education" size="small" effect="plain" type="info">{{ job.education }}</el-tag>
            </div>
            <div class="meta">
              <span><el-icon><OfficeBuilding /></el-icon>{{ job.enterprise_name }}</span>
              <span><el-icon><Clock /></el-icon>发布于 {{ job.published_at }}</span>
              <span><el-icon><View /></el-icon>{{ job.view_count }} 次浏览</span>
            </div>
          </div>

          <div class="actions">
            <el-button :type="job.is_favorite ? 'warning' : 'default'" @click="toggleFavorite">
              <el-icon><StarFilled v-if="job.is_favorite" /><Star v-else /></el-icon>
              {{ job.is_favorite ? '已收藏' : '收藏岗位' }}
            </el-button>
            <el-button type="primary" :disabled="Boolean(job.application)" @click="openApply">
              {{ job.application ? `已投递 · ${job.application.status_name}` : '投递简历' }}
            </el-button>
          </div>
        </div>

        <el-alert
          v-if="job.application"
          class="applied-tip"
          type="success"
          :closable="false"
          show-icon
          :title="`您已投递该岗位，当前状态：${job.application.status_name}`"
          description="投递进度可在「我的投递」中查看。"
        />
      </div>

      <el-row :gutter="16">
        <el-col :xs="24" :lg="16">
          <div class="page-card block">
            <div class="section-title">岗位职责</div>
            <p class="paragraph">{{ job.responsibility || '暂无岗位职责说明' }}</p>

            <div class="section-title second">任职要求</div>
            <p class="paragraph">{{ job.requirement || '暂无任职要求说明' }}</p>
          </div>
        </el-col>

        <el-col :xs="24" :lg="8">
          <div class="page-card block">
            <div class="section-title">企业信息</div>
            <div class="company-name">{{ job.enterprise?.name || job.enterprise_name }}</div>
            <el-descriptions :column="1" size="small" border>
              <el-descriptions-item label="所属行业">{{ job.enterprise?.industry || '—' }}</el-descriptions-item>
              <el-descriptions-item label="企业规模">{{ job.enterprise?.scale || '—' }}</el-descriptions-item>
              <el-descriptions-item label="审核状态">已通过</el-descriptions-item>
            </el-descriptions>
            <div class="intro">{{ job.enterprise?.intro || '暂无企业简介' }}</div>
            <div class="muted">企业与岗位信息为脱敏演示数据，不构成真实招聘承诺。</div>
          </div>
        </el-col>
      </el-row>
    </template>

    <el-dialog v-model="applyVisible" title="确认投递" width="540px">
      <template v-if="profile.completeness?.complete">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="投递岗位">{{ job?.title }}</el-descriptions-item>
          <el-descriptions-item label="使用简历">
            在线简历（{{ profile.name }} · {{ profile.major || '专业待完善' }}）
          </el-descriptions-item>
          <el-descriptions-item label="附件简历">
            <span v-if="profile.resume">{{ profile.resume.file_name }}（{{ profile.resume.file_size_text }}）</span>
            <span v-else class="muted">未上传，可在「简历与意向」页补充</span>
          </el-descriptions-item>
          <el-descriptions-item label="求职意向">
            {{ profile.intend_city }} · {{ profile.intend_direction }}
          </el-descriptions-item>
          <el-descriptions-item label="薪资期望">
            {{ profile.salary_expect_min }}-{{ profile.salary_expect_max }} 元/月
          </el-descriptions-item>
        </el-descriptions>
        <el-alert
          class="dialog-tip"
          type="info"
          :closable="false"
          show-icon
          title="投递内容"
          description="企业可查看在线简历与附件简历（如已上传）；投递后状态变化会通过站内消息通知。"
        />
      </template>
      <el-alert
        v-else
        type="warning"
        :closable="false"
        show-icon
        title="简历与求职意向尚未完善"
        :description="`还缺少：${profile.completeness?.missing?.join('、') || '求职意向信息'}`"
      />
      <template #footer>
        <el-button @click="applyVisible = false">取消</el-button>
        <el-button v-if="profile.completeness?.complete" type="primary" :loading="applying" @click="confirmApply">
          确认投递
        </el-button>
        <el-button v-else type="primary" @click="goProfile">去完善简历</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { addFavorite, getJobDetail, removeFavorite } from '@/api/jobs'
import { createApplication, getStudentProfile } from '@/api/student'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const job = ref(null)
const profile = ref({})
const applyVisible = ref(false)
const applying = ref(false)

const jobTypeTag = computed(() => {
  const map = { internship: 'success', campus: 'primary', social: 'warning' }
  return map[job.value?.job_type] || 'info'
})

async function loadJob() {
  loading.value = true
  job.value = null
  try {
    job.value = await getJobDetail(route.params.id)
  } catch {
    job.value = null
  } finally {
    loading.value = false
  }
}

async function toggleFavorite() {
  if (!job.value) return
  try {
    if (job.value.is_favorite) {
      await removeFavorite(job.value.id)
      job.value.is_favorite = false
      ElMessage.success('已取消收藏')
    } else {
      await addFavorite(job.value.id)
      job.value.is_favorite = true
      ElMessage.success('收藏成功')
    }
  } catch {
    // 提示已统一处理
  }
}

async function openApply() {
  if (job.value?.application) {
    ElMessage.info('您已投递过该岗位')
    return
  }
  try {
    profile.value = await getStudentProfile()
    applyVisible.value = true
  } catch {
    // 提示已统一处理
  }
}

async function confirmApply() {
  applying.value = true
  try {
    const data = await createApplication({ job_id: job.value.id })
    job.value.application = data
    job.value.application_status = data.status
    job.value.application_status_name = data.status_name
    applyVisible.value = false
    ElMessage.success('投递成功，已加入我的投递')
    router.push('/student/applications')
  } catch {
    // 提示已统一处理
  } finally {
    applying.value = false
  }
}

function goProfile() {
  applyVisible.value = false
  router.push('/student/profile')
}

onMounted(loadJob)
watch(() => route.params.id, loadJob)
</script>

<style scoped>
.back-line {
  margin-bottom: 10px;
}

.loading-box {
  min-height: 320px;
}

.head-card {
  margin-bottom: 16px;
}

.head-top {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.title-row {
  display: flex;
  align-items: baseline;
  gap: 14px;
  flex-wrap: wrap;
}

.title-row h2 {
  margin: 0;
  font-size: 24px;
}

.salary {
  color: #e6532f;
  font-size: 20px;
  font-weight: 700;
}

.tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 12px;
}

.meta {
  display: flex;
  gap: 18px;
  flex-wrap: wrap;
  color: #62718a;
  font-size: 13px;
  margin-top: 12px;
}

.meta span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.actions {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding-top: 8px;
}

.applied-tip {
  margin-top: 18px;
}

.block {
  margin-bottom: 16px;
}

.paragraph {
  margin: 0;
  line-height: 1.9;
  color: #3d4a5c;
  white-space: pre-wrap;
}

.second {
  margin-top: 22px;
}

.company-name {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 12px;
}

.intro {
  margin: 14px 0 10px;
  line-height: 1.8;
  color: #4d5b70;
  font-size: 13px;
}

.dialog-tip {
  margin-top: 14px;
}

@media (max-width: 720px) {
  .actions {
    width: 100%;
  }
}
</style>
