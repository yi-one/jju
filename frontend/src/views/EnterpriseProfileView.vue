<template>
  <div>
    <div class="page-card page-head">
      <div>
        <div class="page-title">企业资料</div>
        <div class="muted">资料完整度会影响审核结果，带 * 的字段为必填项</div>
      </div>
      <div class="head-actions">
        <el-tag :type="statusTag.type" effect="dark" round>{{ statusTag.text }}</el-tag>
        <el-button type="primary" :loading="saving" @click="save">保存资料</el-button>
      </div>
    </div>

    <el-alert
      v-if="form.audit_status === 'pending'"
      class="page-card"
      type="warning"
      :closable="false"
      show-icon
      title="企业资料待审核"
      description="就业办审核通过后即可发布岗位；审核结果会通过站内消息通知。"
    />
    <el-alert
      v-else-if="form.audit_status === 'rejected'"
      class="page-card"
      type="error"
      :closable="false"
      show-icon
      title="企业资料被驳回"
      :description="`${form.audit_remark || '请修改资料后重新提交'}（保存后自动重新提交审核）`"
    />
    <el-alert
      v-else
      class="page-card"
      type="success"
      :closable="false"
      show-icon
      title="企业资质已审核通过"
      description="可以前往「岗位管理」发布岗位，并在「投递处理」中查看与处理学生简历。"
    />

    <div class="page-card form-card" v-loading="loading">
      <el-form label-width="110px" :model="form">
        <el-row :gutter="20">
          <el-col :xs="24" :md="12">
            <el-form-item label="企业名称" required>
              <el-input v-model="form.name" maxlength="100" show-word-limit />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="统一社会信用代码">
              <el-input v-model="form.credit_code" maxlength="32" placeholder="演示环境可填写脱敏代码" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="企业规模">
              <el-select v-model="form.scale" clearable placeholder="请选择">
                <el-option v-for="item in scales" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="所属行业">
              <el-input v-model="form.industry" maxlength="50" placeholder="如：软件和信息技术服务业" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="联系人">
              <el-input v-model="form.contact_person" maxlength="50" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :md="12">
            <el-form-item label="联系电话">
              <el-input v-model="form.contact_phone" maxlength="20" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="企业简介">
              <el-input
                v-model="form.intro"
                type="textarea"
                :rows="5"
                maxlength="2000"
                show-word-limit
                placeholder="介绍企业主营业务、团队规模、招聘方向等"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <el-divider />
      <el-descriptions :column="2" size="small" border>
        <el-descriptions-item label="登录账号">{{ form.account?.username || '—' }}</el-descriptions-item>
        <el-descriptions-item label="账号状态">{{ form.account?.status === 'active' ? '正常' : '已禁用' }}</el-descriptions-item>
        <el-descriptions-item label="账号手机号">{{ form.account?.phone || '—' }}</el-descriptions-item>
        <el-descriptions-item label="账号邮箱">{{ form.account?.email || '—' }}</el-descriptions-item>
        <el-descriptions-item label="审核时间">{{ form.audited_at || '—' }}</el-descriptions-item>
        <el-descriptions-item label="最近更新">{{ form.updated_at || '—' }}</el-descriptions-item>
      </el-descriptions>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getEnterpriseProfile, updateEnterpriseProfile } from '@/api/enterprise'

const loading = ref(false)
const saving = ref(false)
const form = reactive({
  name: '',
  credit_code: '',
  intro: '',
  scale: '',
  industry: '',
  contact_person: '',
  contact_phone: '',
  audit_status: 'pending',
  audit_remark: '',
  audited_at: '',
  updated_at: '',
  account: {},
})

const scales = ['20 人以下', '20-50 人', '50-100 人', '100-500 人', '500-1000 人', '1000 人以上']

const statusTag = computed(() => {
  const map = {
    pending: { text: '待审核', type: 'warning' },
    approved: { text: '已通过', type: 'success' },
    rejected: { text: '已驳回', type: 'danger' },
  }
  return map[form.audit_status] || map.pending
})

async function load() {
  loading.value = true
  try {
    const data = await getEnterpriseProfile()
    Object.assign(form, data)
  } catch {
    // 提示已统一处理
  } finally {
    loading.value = false
  }
}

async function save() {
  if (!form.name || form.name.trim().length < 2) {
    ElMessage.warning('请填写企业名称（至少 2 个字）')
    return
  }
  saving.value = true
  try {
    const data = await updateEnterpriseProfile({
      name: form.name,
      credit_code: form.credit_code,
      intro: form.intro,
      scale: form.scale,
      industry: form.industry,
      contact_person: form.contact_person,
      contact_phone: form.contact_phone,
    })
    Object.assign(form, data)
    ElMessage.success(form.audit_status === 'pending' ? '资料已提交，等待审核' : '企业资料已保存')
  } catch {
    // 提示已统一处理
  } finally {
    saving.value = false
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
  align-items: center;
  gap: 12px;
}

.form-card {
  margin-top: 16px;
}
</style>
