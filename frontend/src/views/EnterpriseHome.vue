<template>
  <div>
    <div class="page-card welcome">
      <div>
        <div class="hello">{{ data.enterprise_name || '企业账号' }}</div>
        <div class="muted">企业端 · 发布岗位、维护资料、处理学生投递</div>
      </div>
      <el-tag :type="statusTag.type" effect="dark" round>{{ statusTag.text }}</el-tag>
    </div>

    <el-alert
      v-if="data.audit_status === 'pending'"
      class="page-card"
      type="warning"
      :closable="false"
      show-icon
      title="企业资料待审核"
      description="就业办审核通过后即可发布岗位；审核结果会通过站内消息通知。"
    />
    <el-alert
      v-else-if="data.audit_status === 'rejected'"
      class="page-card"
      type="error"
      :closable="false"
      show-icon
      title="企业资料被驳回"
      :description="data.audit_remark || '请到「企业资料」修改后重新提交'"
    />

    <el-row :gutter="16" class="stat-row">
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/enterprise/jobs')">
          <div class="label">在招岗位</div>
          <div class="value">{{ data.active_job_count ?? 0 }}</div>
          <div class="muted">全部 {{ data.job_count ?? 0 }} 个岗位</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/enterprise/applications')">
          <div class="label">收到投递</div>
          <div class="value">{{ data.application_count ?? 0 }}</div>
          <div class="muted">累计投递总数</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push({ path: '/enterprise/applications', query: { status: 'screening' } })">
          <div class="label">待筛选</div>
          <div class="value warn">{{ data.screening_count ?? 0 }}</div>
          <div class="muted">需要尽快处理</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push({ path: '/enterprise/jobs', query: { audit_status: 'pending' } })">
          <div class="label">待审核岗位</div>
          <div class="value">{{ data.pending_job_count ?? 0 }}</div>
          <div class="muted">等待就业办审核</div>
        </div>
      </el-col>
    </el-row>

    <div class="page-card quick-card">
      <div class="section-title">常用操作</div>
      <div class="quick-buttons">
        <el-button type="primary" :disabled="data.audit_status !== 'approved'" @click="router.push('/enterprise/jobs/new')">
          <el-icon><Plus /></el-icon>
          发布岗位
        </el-button>
        <el-button @click="router.push('/enterprise/jobs')">
          <el-icon><Briefcase /></el-icon>
          岗位管理
        </el-button>
        <el-button @click="router.push('/enterprise/applications')">
          <el-icon><Tickets /></el-icon>
          投递处理
        </el-button>
        <el-button @click="router.push('/enterprise/profile')">
          <el-icon><OfficeBuilding /></el-icon>
          企业资料
        </el-button>
        <el-button @click="router.push('/analytics')">
          <el-icon><DataAnalysis /></el-icon>
          数据大屏
        </el-button>
      </div>
      <div class="muted tip">{{ data.hint }}</div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { enterpriseOverview } from '@/api/auth'

const router = useRouter()
const data = ref({})

const statusTag = computed(() => {
  const map = {
    pending: { text: '待审核', type: 'warning' },
    approved: { text: '已通过', type: 'success' },
    rejected: { text: '已驳回', type: 'danger' },
  }
  return map[data.value.audit_status] || map.pending
})

onMounted(async () => {
  try {
    data.value = await enterpriseOverview()
  } catch {
    // 提示已统一处理
  }
})
</script>

<style scoped>
.welcome {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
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

.label {
  color: #606c80;
  font-size: 13px;
}

.value {
  font-size: 26px;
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

.quick-buttons {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.tip {
  margin-top: 12px;
}
</style>
