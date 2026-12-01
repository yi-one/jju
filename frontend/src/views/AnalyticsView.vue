<template>
  <div ref="screenRef" class="screen">
    <header class="screen-head">
      <div class="head-title">
        <span class="head-mark"></span>
        <div>
          <h1>九江学院学生就业数据大屏</h1>
          <p>{{ subtitle }}</p>
        </div>
      </div>

      <div class="head-tools">
        <el-radio-group v-model="granularity" size="small" class="period-switch" @change="load">
          <el-radio-button value="month">按月</el-radio-button>
          <el-radio-button value="quarter">按季</el-radio-button>
        </el-radio-group>
        <span class="update-time">更新于 {{ data?.generated_at || '—' }}</span>
        <el-button class="ghost-btn" size="small" :icon="TrendCharts" @click="router.push('/analytics/alumni')">
          往届就业
        </el-button>
        <el-button class="ghost-btn" size="small" :icon="DataLine" @click="router.push('/analytics/algorithm')">
          算法演示
        </el-button>
        <el-button class="ghost-btn" size="small" :icon="Refresh" :loading="loading" @click="load">
          刷新
        </el-button>
        <label class="auto-refresh">
          <el-switch v-model="autoRefresh" size="small" />
          <span>自动刷新</span>
        </label>
        <el-button class="ghost-btn" size="small" :icon="FullScreen" @click="toggleFullscreen">
          全屏
        </el-button>
      </div>
    </header>

    <div v-if="!data && loading" class="boot-loading">
      <el-skeleton :rows="12" animated />
    </div>

    <div v-else-if="!data" class="boot-error">
      <p>数据加载失败，请确认后端已启动后点击刷新。</p>
      <el-button class="ghost-btn" size="small" :icon="Refresh" @click="load">重新加载</el-button>
    </div>

    <template v-else>
      <section class="kpi-grid">
        <article
          v-for="(card, index) in kpiCards"
          :key="card.label"
          class="kpi-card"
          :style="{ '--accent': accentColors[index % accentColors.length] }"
        >
          <div class="kpi-top">
            <span class="kpi-label">{{ card.label }}</span>
            <span class="kpi-dot"></span>
          </div>
          <div class="kpi-value">
            {{ card.value }}<span v-if="card.unit" class="kpi-unit">{{ card.unit }}</span>
          </div>
          <div class="kpi-foot">{{ card.foot }}</div>
        </article>
      </section>

      <section class="grid-main">
        <article class="panel">
          <div class="panel-head">
            <h2>岗位发布与{{ role === 'student' ? '我的投递' : '投递' }}趋势</h2>
            <span>{{ trendTip }}</span>
          </div>
          <div ref="trendRef" class="chart chart-lg"></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h2>岗位方向占比</h2>
            <span>{{ role === 'student' ? '累计发布' : '共' }} {{ fmt(directions.total) }} 个岗位</span>
          </div>
          <div ref="directionRef" class="chart chart-lg"></div>
        </article>
      </section>

      <section class="grid-three">
        <article class="panel">
          <div class="panel-head">
            <h2>薪资分布</h2>
            <span>平均 {{ fmt(salary.avg_salary) }} 元/月</span>
          </div>
          <div ref="salaryRef" class="chart"></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h2>城市流向</h2>
            <span>岗位数 / 投递数</span>
          </div>
          <div ref="cityRef" class="chart"></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h2>投递状态分布</h2>
            <span>录用转化率 {{ funnel.conversion_rate }}%</span>
          </div>
          <div ref="funnelRef" class="chart"></div>
        </article>
      </section>

      <section class="grid-main grid-bottom">
        <article class="panel">
          <div class="panel-head">
            <h2>JD 技能词云</h2>
            <span>基于 {{ skillCloud.total_jobs }} 条岗位 JD · 权重为覆盖岗位数</span>
          </div>
          <div ref="wordRef" class="chart chart-xl"></div>
        </article>

        <article class="panel top-panel">
          <div class="panel-head">
            <h2>热门岗位 TOP5</h2>
            <span>按浏览量排序</span>
          </div>
          <ol class="top-list">
            <li v-for="(job, index) in topJobs" :key="job.id" class="top-item">
              <span class="rank" :class="`rank-${index + 1}`">{{ index + 1 }}</span>
              <div class="top-main">
                <div class="top-title">{{ job.title }}</div>
                <div class="top-meta">{{ job.enterprise }} · {{ job.city }} · {{ job.salary }}</div>
              </div>
              <div class="top-stats">
                <span>{{ fmt(job.view_count) }} 浏览</span>
                <span>{{ job.application_count }} 投递</span>
              </div>
            </li>
            <li v-if="!topJobs.length" class="empty-tip">暂无岗位数据</li>
          </ol>
        </article>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import 'echarts-wordcloud'
import { DataLine, FullScreen, Refresh, TrendCharts } from '@element-plus/icons-vue'
import { getStatsDashboard } from '@/api/stats'

const router = useRouter()

const screenRef = ref(null)
const trendRef = ref(null)
const directionRef = ref(null)
const salaryRef = ref(null)
const cityRef = ref(null)
const funnelRef = ref(null)
const wordRef = ref(null)

const data = ref(null)
const loading = ref(false)
const granularity = ref('month')
const autoRefresh = ref(true)

const charts = {}
let resizeObserver = null
let refreshTimer = null

const accentColors = ['#38bdf8', '#34d399', '#fbbf24', '#a78bfa', '#f472b6', '#22d3ee']
const palette = ['#38bdf8', '#34d399', '#fbbf24', '#a78bfa', '#f472b6', '#22d3ee', '#fb923c', '#60a5fa']

const role = computed(() => data.value?.role || 'admin')
const overview = computed(() => data.value?.overview || {})
const directions = computed(() => data.value?.directions || { items: [], total: 0 })
const salary = computed(() => data.value?.salary || { buckets: [], avg_salary: 0 })
const cities = computed(() => data.value?.cities || { items: [] })
const funnel = computed(() => data.value?.funnel || { items: [], total: 0, conversion_rate: 0 })
const skillCloud = computed(() => data.value?.skill_cloud || { items: [], total_jobs: 0 })
const topJobs = computed(() => data.value?.top_jobs || [])

const subtitle = computed(() => {
  if (!data.value) return ''
  if (role.value === 'enterprise') {
    return `${data.value.enterprise?.name || '本企业'} · 数据口径：本企业岗位与投递记录`
  }
  if (role.value === 'student') {
    return '学生视角 · 全平台累计发布岗位数据 + 我的投递记录（只读）'
  }
  return '管理员视角 · 全平台数据 · 数据口径：审核通过岗位与真实投递记录'
})

const trendTip = computed(() => {
  const trend = data.value?.job_trend
  if (!trend) return ''
  const unit = trend.granularity === 'quarter' ? '近 8 个季度' : '近 12 个月'
  const pending = overview.value.pending_job_total
  const pendingText = pending ? `（含待审 ${fmt(pending)}）` : ''
  return `${unit} · 发布 ${fmt(trend.total_jobs)}${pendingText} · 投递 ${fmt(trend.total_applications)}`
})

const appSeriesName = computed(() => (role.value === 'student' ? '我的投递' : '投递数'))

const kpiCards = computed(() => {
  const o = overview.value
  if (role.value === 'admin') {
    return [
      { label: '学生用户', value: fmt(o.student_total), unit: '人', foot: '平台注册学生账号' },
      {
        label: '合作企业',
        value: fmt(o.enterprise_approved_total),
        unit: '家',
        foot: `企业账号 ${fmt(o.enterprise_total)} 家`,
      },
      {
        label: '岗位总数',
        value: fmt(o.job_total),
        unit: '个',
        foot: `已通过审核 · 在招 ${fmt(o.online_job_total)} · 下架 ${fmt(o.off_job_total)}`,
      },
      {
        label: '累计投递',
        value: fmt(o.application_total),
        unit: '份',
        foot: `待筛选 ${fmt(o.screening_total)} · 面试中 ${fmt(o.interviewing_total)}`,
      },
      { label: '平均月薪', value: fmt(o.avg_salary), unit: '元', foot: '按岗位薪资中值计算' },
      { label: '岗位浏览量', value: fmt(o.view_total), unit: '次', foot: '学生浏览累计' },
    ]
  }
  if (role.value === 'student') {
    return [
      {
        label: '在招岗位',
        value: fmt(o.job_total),
        unit: '个',
        foot: `覆盖 ${cities.value.items.length} 个城市 · 累计发布 ${fmt(directions.value.total)} 个`,
      },
      {
        label: '合作企业',
        value: fmt(o.enterprise_approved_total),
        unit: '家',
        foot: `企业账号 ${fmt(o.enterprise_total)} 家`,
      },
      {
        label: '我的投递',
        value: fmt(o.application_total),
        unit: '份',
        foot: `待筛选 ${fmt(o.screening_total)} 份`,
      },
      {
        label: '面试中',
        value: fmt(o.interviewing_total),
        unit: '个',
        foot: `已录用 ${fmt(o.hired_total)} 个`,
      },
      { label: '平均月薪', value: fmt(o.avg_salary), unit: '元', foot: '全平台岗位薪资中值' },
      { label: '我的收藏', value: fmt(o.favorite_total), unit: '个', foot: '收藏的岗位' },
    ]
  }
  return [
    {
      label: '本企业岗位',
      value: fmt(o.job_total),
      unit: '个',
      foot: `在招 ${fmt(o.online_job_total)} · 下架 ${fmt(o.off_job_total)} · 待审 ${fmt(o.pending_job_total)}`,
    },
    { label: '收到投递', value: fmt(o.application_total), unit: '份', foot: `待筛选 ${fmt(o.screening_total)} 份` },
    { label: '面试中', value: fmt(o.interviewing_total), unit: '人', foot: `已录用 ${fmt(o.hired_total)} 人` },
    { label: '未通过', value: fmt(o.rejected_total), unit: '人', foot: '累计处理' },
    { label: '平均月薪', value: fmt(o.avg_salary), unit: '元', foot: '本企业岗位薪资中值' },
    { label: '岗位浏览', value: fmt(o.view_total), unit: '次', foot: '学生浏览累计' },
  ]
})

const fmt = (value) => Number(value || 0).toLocaleString('zh-CN')

const tooltipStyle = {
  backgroundColor: 'rgba(5, 18, 38, 0.94)',
  borderColor: 'rgba(56, 189, 248, 0.35)',
  borderWidth: 1,
  padding: [8, 12],
  textStyle: { color: '#dbeafe', fontSize: 12 },
  extraCssText: 'box-shadow: 0 10px 32px rgba(0, 0, 0, 0.45); border-radius: 8px;',
}

const axisLine = { lineStyle: { color: 'rgba(148, 163, 184, 0.35)' } }
const axisLabel = { color: '#94a3b8', fontSize: 11 }
const splitLine = { lineStyle: { color: 'rgba(148, 163, 184, 0.12)' } }

function ensure(key, elementRef) {
  if (!elementRef.value) return null
  if (!charts[key]) {
    charts[key] = echarts.init(elementRef.value)
  }
  return charts[key]
}

function setOption(key, elementRef, option) {
  const chart = ensure(key, elementRef)
  if (chart) chart.setOption(option, true)
}

function emptyOption(text = '暂无数据') {
  return {
    title: {
      text,
      left: 'center',
      top: 'middle',
      textStyle: { color: '#64748b', fontSize: 13, fontWeight: 'normal' },
    },
  }
}

function renderTrend() {
  const trend = data.value?.job_trend
  const points = trend?.points || []
  if (!points.length || !trend.total_jobs) {
    setOption('trend', trendRef, emptyOption())
    return
  }
  const labels = points.map((point) => point.label)
  const jobCounts = points.map((point) => point.job_count)
  const appCounts = points.map((point) => point.application_count)

  setOption('trend', trendRef, {
    color: ['#38bdf8', '#fbbf24'],
    tooltip: {
      trigger: 'axis',
      ...tooltipStyle,
      axisPointer: { type: 'line', lineStyle: { color: 'rgba(56, 189, 248, 0.4)' } },
    },
    legend: {
      data: ['岗位发布数', appSeriesName.value],
      top: 0,
      right: 6,
      itemWidth: 12,
      itemHeight: 6,
      textStyle: { color: '#94a3b8', fontSize: 11 },
    },
    grid: { left: 44, right: 18, top: 40, bottom: 28 },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: labels,
      axisLine,
      axisTick: { show: false },
      axisLabel,
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel,
      splitLine,
    },
    series: [
      {
        name: '岗位发布数',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        data: jobCounts,
        lineStyle: { width: 2.5, shadowColor: 'rgba(56, 189, 248, 0.6)', shadowBlur: 12 },
        itemStyle: { color: '#38bdf8' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(56, 189, 248, 0.35)' },
            { offset: 1, color: 'rgba(56, 189, 248, 0)' },
          ]),
        },
      },
      {
        name: appSeriesName.value,
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 5,
        data: appCounts,
        lineStyle: { width: 2, type: 'dashed' },
        itemStyle: { color: '#fbbf24' },
      },
    ],
  })
}

function renderDirection() {
  const items = directions.value.items || []
  const total = directions.value.total || 0
  if (!items.length) {
    setOption('direction', directionRef, emptyOption())
    return
  }
  setOption('direction', directionRef, {
    color: palette,
    tooltip: {
      trigger: 'item',
      ...tooltipStyle,
      formatter: (params) =>
        `${params.marker}${params.name}<br/>岗位数：${params.value}（${params.percent}%）<br/>平均月薪：${fmt(
          params.data.avg_salary
        )} 元`,
    },
    legend: {
      type: 'scroll',
      orient: 'vertical',
      right: 4,
      top: 'middle',
      itemWidth: 10,
      itemHeight: 10,
      itemGap: 10,
      textStyle: { color: '#94a3b8', fontSize: 11 },
    },
    title: [
      {
        text: String(total),
        left: '36%',
        top: '41%',
        textAlign: 'center',
        textStyle: { color: '#e2e8f0', fontSize: 26, fontWeight: 700 },
      },
      {
        text: role.value === 'student' ? '累计发布' : '岗位总数',
        left: '36%',
        top: '53%',
        textAlign: 'center',
        textStyle: { color: '#64748b', fontSize: 11, fontWeight: 'normal' },
      },
    ],
    series: [
      {
        type: 'pie',
        radius: ['48%', '68%'],
        center: ['36%', '52%'],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: 'rgba(6, 20, 40, 0.9)', borderWidth: 2 },
        label: { show: false },
        emphasis: { scale: true, scaleSize: 6 },
        data: items.map((item) => ({
          name: item.direction,
          value: item.count,
          avg_salary: item.avg_salary,
        })),
      },
    ],
  })
}

function renderSalary() {
  const buckets = salary.value.buckets || []
  const hasData = buckets.some((bucket) => bucket.count > 0)
  if (!buckets.length || !hasData) {
    setOption('salary', salaryRef, emptyOption())
    return
  }
  setOption('salary', salaryRef, {
    tooltip: {
      trigger: 'axis',
      ...tooltipStyle,
      formatter: (params) => {
        const item = params[0]
        const bucket = buckets[item.dataIndex]
        return `${item.marker}${bucket.label}<br/>岗位数：${bucket.count}（${bucket.ratio}%）`
      },
    },
    grid: { left: 44, right: 16, top: 30, bottom: 30 },
    xAxis: {
      type: 'category',
      data: buckets.map((bucket) => bucket.label),
      axisLine,
      axisTick: { show: false },
      axisLabel: { ...axisLabel, interval: 0 },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel,
      splitLine,
    },
    series: [
      {
        type: 'bar',
        barWidth: '46%',
        data: buckets.map((bucket) => bucket.count),
        itemStyle: {
          borderRadius: [6, 6, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#38bdf8' },
            { offset: 1, color: 'rgba(56, 189, 248, 0.12)' },
          ]),
        },
        label: { show: true, position: 'top', color: '#cbd5e1', fontSize: 11 },
        emphasis: { itemStyle: { color: '#22d3ee' } },
      },
    ],
  })
}

function renderCity() {
  const items = (cities.value.items || []).slice(0, 8).slice().reverse()
  if (!items.length) {
    setOption('city', cityRef, emptyOption())
    return
  }
  setOption('city', cityRef, {
    color: ['#38bdf8', '#fbbf24'],
    tooltip: { trigger: 'axis', ...tooltipStyle, axisPointer: { type: 'shadow' } },
    legend: {
      data: ['岗位数', '投递数'],
      top: 0,
      right: 4,
      itemWidth: 12,
      itemHeight: 6,
      textStyle: { color: '#94a3b8', fontSize: 11 },
    },
    grid: { left: 54, right: 20, top: 34, bottom: 20 },
    xAxis: {
      type: 'value',
      minInterval: 1,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel,
      splitLine,
    },
    yAxis: {
      type: 'category',
      data: items.map((item) => item.city),
      axisLine,
      axisTick: { show: false },
      axisLabel: { ...axisLabel, fontSize: 12 },
    },
    series: [
      {
        name: '岗位数',
        type: 'bar',
        barWidth: 8,
        data: items.map((item) => item.job_count),
        itemStyle: { borderRadius: 4, color: '#38bdf8' },
        label: { show: true, position: 'right', color: '#7dd3fc', fontSize: 10 },
      },
      {
        name: '投递数',
        type: 'bar',
        barWidth: 8,
        data: items.map((item) => item.application_count),
        itemStyle: { borderRadius: 4, color: '#fbbf24' },
        label: { show: true, position: 'right', color: '#fcd34d', fontSize: 10 },
      },
    ],
  })
}

function renderFunnel() {
  const items = funnel.value.items || []
  const total = funnel.value.total || 0
  if (!items.length || !total) {
    setOption('funnel', funnelRef, emptyOption('暂无投递数据'))
    return
  }
  const statusColors = {
    screening: '#38bdf8',
    interviewing: '#fbbf24',
    hired: '#34d399',
    rejected: '#f87171',
  }
  setOption('funnel', funnelRef, {
    tooltip: {
      trigger: 'item',
      ...tooltipStyle,
      formatter: (params) => `${params.marker}${params.name}<br/>数量：${params.value}（${params.percent}%）`,
    },
    legend: {
      bottom: 0,
      itemWidth: 10,
      itemHeight: 10,
      textStyle: { color: '#94a3b8', fontSize: 11 },
    },
    title: [
      {
        text: String(total),
        left: 'center',
        top: '36%',
        textAlign: 'center',
        textStyle: { color: '#e2e8f0', fontSize: 24, fontWeight: 700 },
      },
      {
        text: '投递总数',
        left: 'center',
        top: '47%',
        textAlign: 'center',
        textStyle: { color: '#64748b', fontSize: 11, fontWeight: 'normal' },
      },
    ],
    series: [
      {
        type: 'pie',
        radius: ['46%', '66%'],
        center: ['50%', '44%'],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: 'rgba(6, 20, 40, 0.9)', borderWidth: 2 },
        label: { show: false },
        emphasis: { scale: true, scaleSize: 5 },
        data: items.map((item) => ({
          name: item.label,
          value: item.count,
          itemStyle: { color: statusColors[item.status] || '#94a3b8' },
        })),
      },
    ],
  })
}

function renderWordCloud() {
  const items = skillCloud.value.items || []
  if (!items.length) {
    setOption('word', wordRef, emptyOption('暂无技能词数据'))
    return
  }
  const itemMap = Object.fromEntries(items.map((item) => [item.name, item]))
  setOption('word', wordRef, {
    tooltip: {
      ...tooltipStyle,
      formatter: (params) => {
        const detail = itemMap[params.name] || {}
        return `${params.marker || ''}<b>${params.name}</b><br/>覆盖岗位：${params.value} 个<br/>出现次数：${
          detail.mentions ?? '-'
        } 次<br/>技能分类：${detail.category || '-'}`
      },
    },
    series: [
      {
        type: 'wordCloud',
        shape: 'circle',
        left: 'center',
        top: 'center',
        width: '96%',
        height: '92%',
        sizeRange: [14, 46],
        rotationRange: [-12, 12],
        rotationStep: 6,
        gridSize: 10,
        drawOutOfBound: false,
        textStyle: {
          fontFamily: 'Microsoft YaHei, PingFang SC, sans-serif',
          fontWeight: 600,
          color: () => palette[Math.floor(Math.random() * palette.length)],
        },
        emphasis: {
          textStyle: { textShadowBlur: 14, textShadowColor: 'rgba(56, 189, 248, 0.85)' },
        },
        data: items.map((item) => ({ name: item.name, value: item.value })),
      },
    ],
  })
}

function renderAll() {
  const renderers = [renderTrend, renderDirection, renderSalary, renderCity, renderFunnel, renderWordCloud]
  renderers.forEach((render) => {
    try {
      render()
    } catch (error) {
      console.warn('[analytics] chart render failed', error)
    }
  })
  Object.values(charts).forEach((chart) => chart.resize())
}

async function load() {
  if (loading.value) return
  loading.value = true
  try {
    const result = await getStatsDashboard({
      granularity: granularity.value,
      periods: granularity.value === 'quarter' ? 8 : 12,
      top: 70,
    })
    data.value = result
    await nextTick()
    renderAll()
  } catch {
    // 错误提示由 axios 拦截器统一处理
  } finally {
    loading.value = false
  }
}

function toggleFullscreen() {
  const element = screenRef.value
  if (!element) return
  if (!document.fullscreenElement) {
    element.requestFullscreen?.()
  } else {
    document.exitFullscreen?.()
  }
}

function startTimer() {
  stopTimer()
  if (autoRefresh.value) {
    refreshTimer = setInterval(load, 60000)
  }
}

function stopTimer() {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

watch(autoRefresh, (enabled) => {
  if (enabled) startTimer()
  else stopTimer()
})

onMounted(() => {
  load()
  startTimer()
  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => {
      Object.values(charts).forEach((chart) => chart.resize())
    })
    if (screenRef.value) resizeObserver.observe(screenRef.value)
  }
})

onBeforeUnmount(() => {
  stopTimer()
  resizeObserver?.disconnect()
  Object.values(charts).forEach((chart) => chart.dispose())
})
</script>

<style scoped>
.screen {
  position: relative;
  min-height: calc(100vh - 108px);
  padding: 18px 20px 26px;
  border-radius: 16px;
  color: #e2e8f0;
  background:
    radial-gradient(circle at 12% 8%, rgba(56, 189, 248, 0.16), transparent 42%),
    radial-gradient(circle at 88% 0%, rgba(167, 139, 250, 0.16), transparent 38%),
    radial-gradient(circle at 50% 100%, rgba(14, 116, 144, 0.2), transparent 55%),
    linear-gradient(160deg, #071426 0%, #0a1b33 48%, #071629 100%);
  overflow: hidden;
}

.screen:fullscreen {
  min-height: 100vh;
  padding: 24px;
  overflow-y: auto;
  border-radius: 0;
}

.screen::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(56, 189, 248, 0.045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(56, 189, 248, 0.045) 1px, transparent 1px);
  background-size: 46px 46px;
  mask-image: radial-gradient(circle at 50% 0%, #000 20%, transparent 78%);
  pointer-events: none;
}

.screen-head,
.kpi-grid,
.grid-main,
.grid-three {
  position: relative;
  z-index: 1;
}

.screen-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.head-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.head-mark {
  width: 6px;
  height: 42px;
  border-radius: 4px;
  background: linear-gradient(180deg, #38bdf8, #a78bfa);
  box-shadow: 0 0 18px rgba(56, 189, 248, 0.6);
}

.screen-head h1 {
  margin: 0;
  font-size: 22px;
  letter-spacing: 2px;
  font-weight: 700;
  background: linear-gradient(90deg, #e0f2fe, #7dd3fc 55%, #c4b5fd);
  -webkit-background-clip: text;
  color: transparent;
}

.screen-head p {
  margin: 6px 0 0;
  font-size: 12px;
  color: #7c93b3;
}

.head-tools {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding-top: 4px;
}

.update-time {
  font-size: 11px;
  color: #64748b;
  font-variant-numeric: tabular-nums;
}

.auto-refresh {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #94a3b8;
  cursor: pointer;
}

.screen :deep(.period-switch .el-radio-button__inner) {
  background: rgba(10, 28, 52, 0.85);
  border-color: rgba(56, 189, 248, 0.28);
  color: #94a3b8;
  font-size: 12px;
}

.screen :deep(.period-switch .el-radio-button__original-radio:checked + .el-radio-button__inner) {
  background: linear-gradient(135deg, #0ea5e9, #2563eb);
  border-color: transparent;
  color: #fff;
  box-shadow: 0 0 16px rgba(37, 99, 235, 0.45);
}

.screen :deep(.ghost-btn) {
  background: rgba(10, 28, 52, 0.85);
  border-color: rgba(56, 189, 248, 0.28);
  color: #bae6fd;
  font-size: 12px;
}

.screen :deep(.ghost-btn:hover) {
  border-color: rgba(56, 189, 248, 0.6);
  color: #e0f2fe;
}

.screen :deep(.el-switch.is-checked .el-switch__core) {
  background: #0ea5e9;
  border-color: #0ea5e9;
}

.boot-loading,
.boot-error {
  position: relative;
  z-index: 1;
  padding: 80px 24px;
  text-align: center;
  color: #94a3b8;
}

.boot-error p {
  margin-bottom: 16px;
  font-size: 13px;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}

.kpi-card {
  position: relative;
  padding: 14px 16px 12px;
  border-radius: 12px;
  border: 1px solid rgba(56, 189, 248, 0.16);
  background: linear-gradient(160deg, rgba(15, 41, 74, 0.9), rgba(8, 24, 44, 0.86));
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04), 0 8px 24px rgba(2, 10, 24, 0.35);
  overflow: hidden;
}

.kpi-card::after {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 2px;
  background: linear-gradient(90deg, var(--accent), transparent 70%);
  opacity: 0.85;
}

.kpi-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.kpi-label {
  font-size: 12px;
  color: #8aa4c4;
  letter-spacing: 0.5px;
}

.kpi-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 10px var(--accent);
}

.kpi-value {
  margin: 6px 0 4px;
  font-size: 28px;
  line-height: 1.1;
  font-weight: 700;
  color: #f1f5f9;
  font-variant-numeric: tabular-nums;
}

.kpi-unit {
  margin-left: 4px;
  font-size: 11px;
  font-weight: 400;
  color: #64748b;
}

.kpi-foot {
  font-size: 11px;
  color: #64748b;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.grid-main {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  gap: 12px;
  margin-bottom: 12px;
}

.grid-three {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}

.grid-bottom {
  margin-bottom: 0;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
}

.panel {
  position: relative;
  padding: 12px 14px 8px;
  border-radius: 12px;
  border: 1px solid rgba(56, 189, 248, 0.14);
  background: linear-gradient(165deg, rgba(11, 30, 55, 0.92), rgba(7, 20, 38, 0.88));
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03), 0 10px 30px rgba(2, 10, 24, 0.32);
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 4px;
}

.panel-head h2 {
  position: relative;
  margin: 0;
  padding-left: 10px;
  font-size: 14px;
  font-weight: 600;
  color: #dbeafe;
  letter-spacing: 0.5px;
}

.panel-head h2::before {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 13px;
  border-radius: 2px;
  background: linear-gradient(180deg, #38bdf8, #a78bfa);
}

.panel-head span {
  font-size: 11px;
  color: #64748b;
  white-space: nowrap;
}

.chart {
  width: 100%;
  height: 268px;
}

.chart-lg {
  height: 318px;
}

.chart-xl {
  height: 380px;
}

.top-panel {
  display: flex;
  flex-direction: column;
}

.top-list {
  list-style: none;
  margin: 8px 0 0;
  padding: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.top-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 10px;
  border-radius: 10px;
  background: rgba(13, 35, 63, 0.72);
  border: 1px solid rgba(56, 189, 248, 0.08);
}

.rank {
  width: 24px;
  height: 24px;
  flex: 0 0 24px;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  color: #94a3b8;
  background: rgba(148, 163, 184, 0.12);
}

.rank-1 {
  color: #0b1220;
  background: linear-gradient(135deg, #fbbf24, #f59e0b);
}

.rank-2 {
  color: #0b1220;
  background: linear-gradient(135deg, #e2e8f0, #94a3b8);
}

.rank-3 {
  color: #1c1207;
  background: linear-gradient(135deg, #fdba74, #c2410c);
}

.top-main {
  min-width: 0;
  flex: 1;
}

.top-title {
  font-size: 13px;
  font-weight: 600;
  color: #e2e8f0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.top-meta {
  margin-top: 3px;
  font-size: 11px;
  color: #64748b;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.top-stats {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
  font-size: 10px;
  color: #7dd3fc;
  font-variant-numeric: tabular-nums;
}

.empty-tip {
  padding: 40px 0;
  text-align: center;
  font-size: 12px;
  color: #64748b;
  list-style: none;
}

@media (max-width: 1500px) {
  .kpi-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1200px) {
  .grid-main,
  .grid-bottom {
    grid-template-columns: minmax(0, 1fr);
  }

  .grid-three {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .kpi-grid,
  .grid-three {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .screen {
    padding: 14px;
  }

  .screen-head h1 {
    font-size: 18px;
  }
}

@media (max-width: 640px) {
  .kpi-grid,
  .grid-three {
    grid-template-columns: minmax(0, 1fr);
  }

  .head-tools {
    width: 100%;
  }
}
</style>
