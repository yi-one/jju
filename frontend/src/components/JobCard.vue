<template>
  <div class="job-card" @click="$emit('open', job)">
    <div class="job-main">
      <div class="job-head">
        <h3 class="job-title">{{ job.title }}</h3>
        <span class="salary">{{ job.salary_text }}</span>
      </div>

      <div class="tags">
        <el-tag size="small" :type="jobTypeTag" effect="light">{{ job.job_type_name }}</el-tag>
        <el-tag v-if="job.direction" size="small" effect="plain" type="info">{{ job.direction }}</el-tag>
        <el-tag v-if="job.city" size="small" effect="plain" type="info">{{ job.city }}</el-tag>
        <el-tag v-if="job.education" size="small" effect="plain" type="info">{{ job.education }}</el-tag>
        <el-tag
          v-for="reason in job.match_reasons || []"
          :key="reason"
          size="small"
          effect="plain"
          type="success"
        >
          {{ reason }}
        </el-tag>
      </div>

      <div class="company">
        <el-icon><OfficeBuilding /></el-icon>
        <span>{{ job.enterprise_name }}</span>
      </div>

      <div class="meta">
        <span><el-icon><Clock /></el-icon>{{ job.published_at }}</span>
        <span><el-icon><View /></el-icon>{{ job.view_count }} 次浏览</span>
        <el-tag v-if="job.application_status" size="small" effect="plain" type="success">
          {{ job.application_status_name }}
        </el-tag>
      </div>
    </div>

    <div class="job-side" @click.stop>
      <el-button text :type="job.is_favorite ? 'warning' : 'info'" @click="$emit('toggle-favorite', job)">
        <el-icon><StarFilled v-if="job.is_favorite" /><Star v-else /></el-icon>
        {{ job.is_favorite ? '已收藏' : '收藏' }}
      </el-button>
      <el-button type="primary" plain size="small" @click="$emit('open', job)">查看详情</el-button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  job: { type: Object, required: true },
})

defineEmits(['open', 'toggle-favorite'])

const jobTypeTag = computed(() => {
  const map = { internship: 'success', campus: 'primary', social: 'warning' }
  return map[props.job.job_type] || 'info'
})
</script>

<style scoped>
.job-card {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 18px 22px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 12px;
  cursor: pointer;
  transition: box-shadow 0.2s, transform 0.2s, border-color 0.2s;
}

.job-card:hover {
  border-color: #c6d8f5;
  box-shadow: 0 8px 22px rgba(31, 75, 143, 0.1);
  transform: translateY(-1px);
}

.job-main {
  min-width: 0;
  flex: 1;
}

.job-head {
  display: flex;
  align-items: baseline;
  gap: 14px;
  flex-wrap: wrap;
}

.job-title {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: #1f2d3d;
}

.salary {
  color: #e6532f;
  font-size: 16px;
  font-weight: 600;
}

.tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 10px;
}

.company {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #4a5a70;
  font-size: 13px;
  margin-top: 10px;
}

.meta {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  color: #8a94a6;
  font-size: 12px;
  margin-top: 10px;
}

.meta span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.job-side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  justify-content: center;
  gap: 8px;
  flex-shrink: 0;
}

@media (max-width: 720px) {
  .job-card {
    flex-direction: column;
    gap: 8px;
  }

  .job-side {
    flex-direction: row;
    align-items: center;
  }
}
</style>
