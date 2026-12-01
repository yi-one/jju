<template>
  <div>
    <div class="page-card welcome">
      <div>
        <div class="hello">管理后台 · 概览</div>
        <div class="muted">就业办管理员 · 企业审核、岗位审核、用户与公告管理</div>
      </div>
      <el-tag type="danger" effect="dark" round>管理员</el-tag>
    </div>

    <el-row :gutter="16" class="stat-row">
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/admin/enterprises')">
          <div class="label">待审核企业</div>
          <div class="value warn">{{ data.pending_enterprise_total ?? 0 }}</div>
          <div class="muted">企业总数 {{ data.enterprise_total ?? 0 }}</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/admin/jobs')">
          <div class="label">待审核岗位</div>
          <div class="value warn">{{ data.pending_job_total ?? 0 }}</div>
          <div class="muted">岗位总数 {{ data.job_total ?? 0 }}</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat clickable" @click="router.push('/admin/users')">
          <div class="label">账号总数</div>
          <div class="value">{{ data.user_total ?? 0 }}</div>
          <div class="muted">学生 {{ data.student_total ?? 0 }} · 企业 {{ data.enterprise_total ?? 0 }}</div>
        </div>
      </el-col>
      <el-col :xs="12" :sm="6">
        <div class="page-card stat">
          <div class="label">累计投递</div>
          <div class="value">{{ data.application_total ?? 0 }}</div>
          <div class="muted">在招岗位 {{ data.online_job_total ?? 0 }}</div>
        </div>
      </el-col>
    </el-row>

    <div class="page-card quick-card">
      <div class="section-title">审核与管理工作台</div>
      <div class="quick-grid">
        <div class="quick-item" @click="router.push('/admin/enterprises')">
          <div class="quick-title">企业审核</div>
          <div class="muted">审核企业资质，驳回需填写原因</div>
        </div>
        <div class="quick-item" @click="router.push('/admin/jobs')">
          <div class="quick-title">岗位审核</div>
          <div class="muted">审核通过后岗位才会出现在学生端</div>
        </div>
        <div class="quick-item" @click="router.push('/admin/users')">
          <div class="quick-title">用户管理</div>
          <div class="muted">禁用 / 启用账号、重置密码</div>
        </div>
        <div class="quick-item" @click="router.push('/admin/invitation-codes')">
          <div class="quick-title">邀请码管理</div>
          <div class="muted">批量生成、停用与查看使用记录</div>
        </div>
        <div class="quick-item" @click="router.push('/admin/notices')">
          <div class="quick-title">公告管理</div>
          <div class="muted">发布、编辑与上下架公告</div>
        </div>
        <div class="quick-item" @click="router.push('/analytics')">
          <div class="quick-title">数据大屏</div>
          <div class="muted">岗位趋势、薪资分布、城市流向与技能词云</div>
        </div>
        <div class="quick-item" @click="router.push('/messages')">
          <div class="quick-title">消息中心</div>
          <div class="muted">未读消息 {{ data.unread_count ?? 0 }} 条</div>
        </div>
      </div>
      <div class="muted tip">{{ data.hint }}</div>
    </div>

    <div class="page-card roadmap">
      <div class="section-title">版本进度（V5 完善与部署）</div>
      <el-steps :active="6" finish-status="success" align-center>
        <el-step title="V0 设计定稿" description="架构 / ER / 接口 / 页面清单" />
        <el-step title="V1 登录与权限" description="注册登录、角色权限、IP 白名单" />
        <el-step title="V2 岗位闭环" description="浏览、收藏、投递、记录" />
        <el-step title="V3 企业与管理" description="发岗、审核、状态流转、消息" />
        <el-step title="V4 数据大屏" description="统计图表与技能词云" />
        <el-step title="V5 完善与部署" description="附件简历、推荐、安全检查、服务器部署" />
      </el-steps>
      <div class="muted tip">V5 已上线附件简历与规则推荐，并完成安全检查与部署配置。</div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { adminOverview } from '@/api/auth'

const router = useRouter()
const data = ref({})

onMounted(async () => {
  try {
    data.value = await adminOverview()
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
  margin-bottom: 8px;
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
  margin: 16px 0;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.quick-item {
  padding: 14px 16px;
  background: #f7f9fc;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s;
}

.quick-item:hover {
  background: #eef4ff;
}

.quick-title {
  font-weight: 600;
  margin-bottom: 4px;
}

.roadmap {
  padding-bottom: 24px;
}

.tip {
  text-align: center;
  margin-top: 10px;
}
</style>
