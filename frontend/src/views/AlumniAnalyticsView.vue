<template>
  <div ref="screenRef" class="alumni-screen">
    <header class="screen-head">
      <div class="head-title">
        <span class="head-mark"></span>
        <div>
          <h1>往届就业数据分析 <span class="mock-badge">模拟数据</span></h1>
          <p>{{ subtitle }}</p>
        </div>
      </div>

      <div class="head-tools">
        <el-button class="ghost-btn" size="small" :icon="Back" @click="router.push('/analytics')">
          返回数据大屏
        </el-button>
        <el-button class="ghost-btn" size="small" :icon="DataLine" @click="router.push('/analytics/algorithm')">
          算法演示
        </el-button>
        <el-select v-model="grade" size="small" class="grade-select" @change="load">
          <el-option v-for="item in gradeOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <span class="update-time">更新于 {{ meta.generated_at || '—' }}</span>
        <el-button class="ghost-btn" size="small" :icon="Refresh" :loading="loading" @click="load">
          刷新
        </el-button>
        <el-button class="ghost-btn" size="small" :icon="FullScreen" @click="toggleFullscreen">
          全屏
        </el-button>
      </div>
    </header>

    <div v-if="!data && loading" class="boot-loading">
      <el-skeleton :rows="10" animated />
    </div>

    <div v-else-if="!data" class="boot-error">
      <p>{{ error || '数据加载失败，请确认后端已启动后点击刷新。' }}</p>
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
            <h2>五届就业趋势</h2>
            <span>落实率 / 升学率 / 对口率 / 平均月薪</span>
          </div>
          <div ref="trendRef" class="chart chart-lg"></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h2>毕业去向结构</h2>
            <span>签约就业 / 升学 / 灵活就业 / 未落实</span>
          </div>
          <div ref="statusRef" class="chart chart-lg"></div>
        </article>
      </section>

      <section class="grid-three">
        <article class="panel">
          <div class="panel-head">
            <h2>分专业就业质量</h2>
            <span>{{ majorScopeLabel }}</span>
          </div>
          <div ref="majorRef" class="chart"></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h2>地区流向</h2>
            <span>就业者（含灵活就业）</span>
          </div>
          <div ref="regionRef" class="chart"></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h2>行业分布</h2>
            <span>{{ majorScopeLabel }} · 就业者</span>
          </div>
          <div ref="industryRef" class="chart"></div>
        </article>
      </section>

      <section class="grid-main grid-bottom">
        <article class="panel">
          <div class="panel-head">
            <h2>分届薪资分布</h2>
            <span>箱线图：最低 / Q1 / 中位数 / Q3 / 最高</span>
          </div>
          <div ref="salaryRef" class="chart chart-lg"></div>
        </article>

        <article class="panel note-panel">
          <div class="panel-head">
            <h2>数据与口径说明</h2>
            <span class="mock-text">模拟构造</span>
          </div>
          <ul class="note-list">
            <li>本页数据为按学校公开就业质量报告统计特征构造的<strong>模拟数据集</strong>，不是真实毕业生记录。</li>
            <li>样本：2021–2025 届 × 6 个专业 × 60 人 = 1,800 条；原始数据含缺失、异常、格式不统一与重复，经 pandas 清洗后入库。</li>
            <li>落实率 =（签约就业 + 升学 + 灵活就业）/ 总人数；对口率、留赣率以签约就业者为分母。</li>
            <li>行业、地区分布统计就业者（含灵活就业）；薪资只统计签约就业者。</li>
          </ul>
          <div class="source-line">数据批次 {{ meta.source_batch || '—' }} · 共 {{ fmt(meta.total_records) }} 条明细</div>
        </article>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { Back, DataLine, FullScreen, Refresh } from '@element-plus/icons-vue'
import { getAlumniDashboard } from '@/api/alumni'

const router = useRouter()
const screenRef = ref(null)
const trendRef = ref(null)
const statusRef = ref(null)
const majorRef = ref(null)
const regionRef = ref(null)
const industryRef = ref(null)
const salaryRef = ref(null)

const data = ref(null)
const loading = ref(false)
const error = ref('')
const grade = ref(2025)

const gradeOptions = [
  { value: 2025, label: '2025 届（最新）' },
  { value: 2024, label: '2024 届' },
  { value: 2023, label: '2023 届' },
  { value: 2022, label: '2022 届' },
  { value: 2021, label: '2021 届' },
  { value: 0, label: '五届合计' },
]

const accentColors = ['#38bdf8', '#34d399', '#fbbf24', '#a78bfa', '#f472b6', '#22d3ee']
const chartColors = ['#38bdf8', '#34d399', '#fbbf24', '#a78bfa', '#f472b6', '#22d3ee']
const tooltipStyle = {
  backgroundColor: 'rgba(8, 22, 42, 0.94)',
  borderColor: 'rgba(56, 189, 248, 0.35)',
  textStyle: { color: '#e2e8f0', fontSize: 12 },
}

const charts = {}
let resizeObserver = null

const meta = computed(() => data.value?.meta || {})
const overview = computed(() => data.value?.overview || {})
const trendPoints = computed(() => data.value?.trend?.points || [])
const statusPoints = computed(() => trendPoints.value)
const majorItems = computed(() => data.value?.major_compare?.items || [])
const regionFlow = computed(() => data.value?.region_flow || { grades: [], series: [] })
const industryItems = computed(() => data.value?.industry?.items || [])
const salaryPoints = computed(() => data.value?.salary?.points || [])

const majorScopeLabel = computed(() => data.value?.major_compare?.label || '最新一届')

const subtitle = computed(() => {
  if (!data.value) return ''
  return `2021–2025 届 · 计算机与大数据科学学院 · 6 个专业 · ${fmt(meta.value.total_records)} 条模拟明细`
})

const kpiCards = computed(() => {
  const o = overview.value
  return [
    {
      label: '毕业去向落实率',
      value: `${o.placement_rate ?? 0}`,
      unit: '%',
      foot: `就业 ${fmt(o.employed)} · 升学 ${fmt(o.further_study)} · 灵活 ${fmt(o.flexible)}`,
    },
    {
      label: '升学率',
      value: `${o.study_rate ?? 0}`,
      unit: '%',
      foot: `升学 ${fmt(o.further_study)} 人 / 样本 ${fmt(o.sample_size)} 人`,
    },
    {
      label: '专业对口率',
      value: `${o.relevance_rate ?? 0}`,
      unit: '%',
      foot: '签约就业者中高对口 + 部分对口',
    },
    {
      label: '留赣率',
      value: `${o.stay_rate ?? 0}`,
      unit: '%',
      foot: '签约就业者中江西省内就业',
    },
    {
      label: '平均月薪',
      value: fmt(o.avg_salary),
      unit: '元',
      foot: `中位数 ${fmt(o.salary_median)} 元 / 月`,
    },
    {
      label: '样本量',
      value: fmt(o.sample_size),
      unit: '人',
      foot: `${o.label || '最新一届'} · 6 个专业`,
    },
  ]
})

function fmt(value) {
  return Number(value || 0).toLocaleString('zh-CN')
}

function percent(value) {
  return `${Number(value || 0).toFixed(1)}%`
}

function shortMajor(value) {
  return {
    '数据科学与大数据技术': '数据科学',
    '计算机科学与技术': '计算机',
    '信息管理与信息系统': '信管',
  }[value] || value
}

async function load() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    data.value = await getAlumniDashboard({ grade: grade.value })
    await nextTick()
    renderCharts()
  } catch (e) {
    if (!data.value) error.value = '往届就业数据加载失败，请确认后端已启动。'
  } finally {
    loading.value = false
  }
}

function getChart(key, element) {
  if (!element) return null
  if (!charts[key]) {
    charts[key] = echarts.init(element)
  }
  return charts[key]
}

function renderCharts() {
  renderTrend()
  renderStatus()
  renderMajor()
  renderRegion()
  renderIndustry()
  renderSalary()
}

function renderTrend() {
  const chart = getChart('trend', trendRef.value)
  const points = trendPoints.value
  if (!chart) return
  chart.setOption(
    {
      color: ['#38bdf8', '#34d399', '#fbbf24', '#f472b6'],
      tooltip: {
        trigger: 'axis',
        ...tooltipStyle,
        formatter: (params) => {
          const point = points[params[0]?.dataIndex ?? 0]
          if (!point) return ''
          return [
            `<b>${point.label}</b>`,
            `落实率：${percent(point.placement_rate)}`,
            `升学率：${percent(point.study_rate)}`,
            `对口率：${percent(point.relevance_rate)}`,
            `平均月薪：${fmt(point.avg_salary)} 元`,
          ].join('<br/>')
        },
      },
      legend: {
        top: 0,
        right: 8,
        itemWidth: 12,
        itemHeight: 7,
        textStyle: { color: '#94a3b8', fontSize: 11 },
      },
      grid: { left: 42, right: 54, top: 42, bottom: 30 },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: points.map((point) => point.label),
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 11 },
      },
      yAxis: [
        {
          type: 'value',
          name: '%',
          min: 60,
          max: 95,
          nameTextStyle: { color: '#64748b', fontSize: 10 },
          axisLabel: { color: '#64748b', fontSize: 10, formatter: '{value}' },
          splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
        },
        {
          type: 'value',
          name: '元',
          min: 5000,
          max: 8500,
          nameTextStyle: { color: '#64748b', fontSize: 10 },
          axisLabel: { color: '#64748b', fontSize: 10, formatter: '{value}' },
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: '落实率',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 7,
          data: points.map((point) => point.placement_rate),
          lineStyle: { width: 3 },
          areaStyle: { color: 'rgba(56, 189, 248, 0.12)' },
        },
        {
          name: '升学率',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 5,
          data: points.map((point) => point.study_rate),
          lineStyle: { width: 2 },
        },
        {
          name: '对口率',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 5,
          data: points.map((point) => point.relevance_rate),
          lineStyle: { width: 2, type: 'dashed' },
        },
        {
          name: '平均月薪',
          type: 'line',
          yAxisIndex: 1,
          smooth: true,
          symbol: 'diamond',
          symbolSize: 6,
          data: points.map((point) => point.avg_salary),
          lineStyle: { width: 2, type: 'dotted' },
        },
      ],
    },
    true
  )
}

function renderStatus() {
  const chart = getChart('status', statusRef.value)
  const points = statusPoints.value
  if (!chart) return
  const series = [
    { name: '签约就业', key: 'employed', color: '#38bdf8' },
    { name: '升学', key: 'further_study', color: '#34d399' },
    { name: '灵活就业', key: 'flexible', color: '#fbbf24' },
    { name: '未落实', key: 'unemployed', color: '#f472b6' },
  ]
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        ...tooltipStyle,
        formatter: (params) => {
          const point = points[params[0]?.dataIndex ?? 0]
          if (!point) return ''
          return [
            `<b>${point.label}</b>`,
            ...params.map((item) => `${item.marker}${item.seriesName}：${item.value} 人`),
            `合计：${point.total} 人`,
          ].join('<br/>')
        },
      },
      legend: {
        top: 0,
        right: 4,
        itemWidth: 10,
        itemHeight: 7,
        textStyle: { color: '#94a3b8', fontSize: 10 },
      },
      grid: { left: 42, right: 16, top: 48, bottom: 30 },
      xAxis: {
        type: 'category',
        data: points.map((point) => point.label),
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 11 },
      },
      yAxis: {
        type: 'value',
        name: '人',
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLabel: { color: '#64748b', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
      },
      series: series.map((item) => ({
        name: item.name,
        type: 'bar',
        stack: 'status',
        barWidth: '44%',
        data: points.map((point) => point[item.key]),
        itemStyle: { color: item.color, borderRadius: [0, 0, 0, 0] },
      })),
    },
    true
  )
}

function renderMajor() {
  const chart = getChart('major', majorRef.value)
  const items = majorItems.value
  if (!chart) return
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        ...tooltipStyle,
        formatter: (params) => {
          const item = items[params[0]?.dataIndex ?? 0]
          if (!item) return ''
          return [
            `<b>${item.major}</b>`,
            `落实率：${percent(item.placement_rate)}`,
            `升学率：${percent(item.study_rate)}`,
            `对口率：${percent(item.relevance_rate)}`,
            `平均月薪：${fmt(item.avg_salary)} 元`,
          ].join('<br/>')
        },
      },
      legend: {
        top: 0,
        right: 2,
        itemWidth: 10,
        itemHeight: 7,
        textStyle: { color: '#94a3b8', fontSize: 10 },
      },
      grid: { left: 86, right: 18, top: 42, bottom: 26 },
      xAxis: {
        type: 'value',
        min: 0,
        max: 100,
        axisLabel: { color: '#64748b', fontSize: 10, formatter: '{value}%' },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
      },
      yAxis: {
        type: 'category',
        data: items.map((item) => shortMajor(item.major)),
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: '#cbd5e1', fontSize: 11 },
      },
      series: [
        {
          name: '落实率',
          type: 'bar',
          barWidth: 8,
          data: items.map((item) => item.placement_rate),
          itemStyle: { color: chartColors[0], borderRadius: [0, 4, 4, 0] },
        },
        {
          name: '升学率',
          type: 'bar',
          barWidth: 8,
          data: items.map((item) => item.study_rate),
          itemStyle: { color: chartColors[1], borderRadius: [0, 4, 4, 0] },
        },
        {
          name: '对口率',
          type: 'bar',
          barWidth: 8,
          data: items.map((item) => item.relevance_rate),
          itemStyle: { color: chartColors[2], borderRadius: [0, 4, 4, 0] },
        },
      ],
    },
    true
  )
}

function renderRegion() {
  const chart = getChart('region', regionRef.value)
  const flow = regionFlow.value
  if (!chart) return
  const regionColors = ['#38bdf8', '#34d399', '#fbbf24', '#a78bfa']
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        ...tooltipStyle,
      },
      legend: {
        top: 0,
        right: 2,
        itemWidth: 10,
        itemHeight: 7,
        textStyle: { color: '#94a3b8', fontSize: 10 },
      },
      grid: { left: 42, right: 16, top: 48, bottom: 30 },
      xAxis: {
        type: 'category',
        data: flow.grades.map((item) => `${item}`),
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 11 },
      },
      yAxis: {
        type: 'value',
        name: '人',
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLabel: { color: '#64748b', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
      },
      series: flow.series.map((item, index) => ({
        name: item.name,
        type: 'bar',
        stack: 'region',
        barWidth: '44%',
        data: item.data,
        itemStyle: { color: regionColors[index % regionColors.length] },
      })),
    },
    true
  )
}

function renderIndustry() {
  const chart = getChart('industry', industryRef.value)
  const items = industryItems.value
  const total = items.reduce((sum, item) => sum + item.count, 0)
  if (!chart) return
  chart.setOption(
    {
      tooltip: {
        trigger: 'item',
        ...tooltipStyle,
        formatter: (param) => `${param.marker}${param.name}：${param.value} 人（${param.percent}%）`,
      },
      legend: {
        orient: 'vertical',
        right: 2,
        top: 'middle',
        itemWidth: 9,
        itemHeight: 9,
        itemGap: 9,
        textStyle: { color: '#94a3b8', fontSize: 10 },
      },
      title: [
        {
          text: fmt(total),
          left: '34%',
          top: '40%',
          textAlign: 'center',
          textStyle: { color: '#e2e8f0', fontSize: 25, fontWeight: 700 },
        },
        {
          text: '就业者',
          left: '34%',
          top: '53%',
          textAlign: 'center',
          textStyle: { color: '#64748b', fontSize: 10, fontWeight: 'normal' },
        },
      ],
      series: [
        {
          type: 'pie',
          radius: ['48%', '68%'],
          center: ['34%', '52%'],
          avoidLabelOverlap: true,
          itemStyle: { borderColor: 'rgba(6, 20, 40, 0.9)', borderWidth: 2 },
          label: { show: false },
          emphasis: { scale: true, scaleSize: 6 },
          data: items.map((item, index) => ({
            name: item.industry,
            value: item.count,
            itemStyle: { color: chartColors[index % chartColors.length] },
          })),
        },
      ],
    },
    true
  )
}

function renderSalary() {
  const chart = getChart('salary', salaryRef.value)
  const points = salaryPoints.value
  if (!chart) return
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        ...tooltipStyle,
        formatter: (params) => {
          const point = points[params[0]?.dataIndex ?? 0]
          if (!point) return ''
          return [
            `<b>${point.label}</b>`,
            `就业样本：${point.count} 人`,
            `最低 / Q1：${fmt(point.min)} / ${fmt(point.q1)} 元`,
            `中位数 / Q3：${fmt(point.median)} / ${fmt(point.q3)} 元`,
            `最高：${fmt(point.max)} 元`,
            `平均：${fmt(point.avg)} 元`,
          ].join('<br/>')
        },
      },
      legend: {
        top: 0,
        right: 8,
        itemWidth: 12,
        itemHeight: 7,
        textStyle: { color: '#94a3b8', fontSize: 11 },
      },
      grid: { left: 56, right: 24, top: 36, bottom: 30 },
      xAxis: {
        type: 'category',
        data: points.map((point) => point.label),
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 11 },
      },
      yAxis: {
        type: 'value',
        name: '元/月',
        min: 4000,
        max: 12000,
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLabel: { color: '#64748b', fontSize: 10, formatter: '{value}' },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
      },
      series: [
        {
          name: '薪资区间',
          type: 'boxplot',
          data: points.map((point) => [point.min, point.q1, point.median, point.q3, point.max]),
          boxWidth: [18, 34],
          itemStyle: { color: 'rgba(56, 189, 248, 0.18)', borderColor: '#38bdf8', borderWidth: 1.5 },
        },
        {
          name: '平均月薪',
          type: 'line',
          data: points.map((point) => point.avg),
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: { color: '#fbbf24', width: 2, type: 'dashed' },
          itemStyle: { color: '#fbbf24' },
        },
      ],
    },
    true
  )
}

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    screenRef.value?.requestFullscreen?.()
  } else {
    document.exitFullscreen?.()
  }
}

onMounted(() => {
  load()
  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => {
      Object.values(charts).forEach((chart) => chart.resize())
    })
    if (screenRef.value) resizeObserver.observe(screenRef.value)
  }
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  Object.values(charts).forEach((chart) => chart.dispose())
})
</script>

<style scoped>
.alumni-screen {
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

.alumni-screen:fullscreen {
  min-height: 100vh;
  padding: 24px;
  overflow-y: auto;
  border-radius: 0;
}

.alumni-screen::before {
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
  letter-spacing: 1px;
  font-weight: 700;
  background: linear-gradient(90deg, #e0f2fe, #7dd3fc 55%, #c4b5fd);
  -webkit-background-clip: text;
  color: transparent;
}

.mock-badge {
  display: inline-block;
  margin-left: 8px;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid rgba(251, 191, 36, 0.4);
  background: rgba(251, 191, 36, 0.12);
  color: #fbbf24;
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0;
  vertical-align: 3px;
}

.screen-head p {
  margin: 6px 0 0;
  font-size: 12px;
  color: #7c93b3;
}

.head-tools {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding-top: 4px;
}

.update-time {
  font-size: 11px;
  color: #64748b;
  font-variant-numeric: tabular-nums;
}

.alumni-screen :deep(.ghost-btn) {
  background: rgba(10, 28, 52, 0.85);
  border-color: rgba(56, 189, 248, 0.28);
  color: #bae6fd;
  font-size: 12px;
}

.alumni-screen :deep(.ghost-btn:hover) {
  border-color: rgba(56, 189, 248, 0.6);
  color: #e0f2fe;
}

.alumni-screen :deep(.grade-select .el-select__wrapper) {
  background: rgba(10, 28, 52, 0.85);
  border: 1px solid rgba(56, 189, 248, 0.28);
  box-shadow: none;
}

.alumni-screen :deep(.grade-select .el-select__selected-item) {
  color: #bae6fd;
  font-size: 12px;
}

.alumni-screen :deep(.grade-select .el-select__caret) {
  color: #7dd3fc;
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

.mock-text {
  color: #fbbf24 !important;
}

.chart {
  width: 100%;
  height: 286px;
}

.chart-lg {
  height: 318px;
}

.note-panel {
  padding-bottom: 14px;
}

.note-list {
  margin: 8px 0 0;
  padding-left: 16px;
  color: #94a3b8;
  font-size: 12px;
  line-height: 1.75;
}

.note-list strong {
  color: #fbbf24;
  font-weight: 600;
}

.source-line {
  margin-top: 10px;
  padding-top: 9px;
  border-top: 1px dashed rgba(56, 189, 248, 0.18);
  color: #64748b;
  font-size: 11px;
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

  .alumni-screen {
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
