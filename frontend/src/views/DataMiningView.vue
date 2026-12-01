<template>
  <div ref="screenRef" class="mining-screen">
    <header class="screen-head">
      <div class="head-title">
        <span class="head-mark"></span>
        <div>
          <h1>数据挖掘算法演示 <span class="mock-badge">模拟数据</span></h1>
          <p>{{ subtitle }}</p>
        </div>
      </div>

      <div class="head-tools">
        <el-button class="ghost-btn" size="small" :icon="TrendCharts" @click="router.push('/analytics/alumni')">
          往届就业专区
        </el-button>
        <span class="update-time">训练于 {{ meta.generated_at || '—' }}</span>
        <el-button class="ghost-btn" size="small" :icon="Refresh" :loading="loading" @click="load">
          刷新
        </el-button>
        <el-button class="ghost-btn" size="small" :icon="FullScreen" @click="toggleFullscreen">
          全屏
        </el-button>
      </div>
    </header>

    <div v-if="!data && loading" class="boot-loading">
      <el-skeleton :rows="12" animated />
    </div>

    <div v-else-if="!data" class="boot-error">
      <p>{{ error || '算法结果加载失败，请确认后端已启动。' }}</p>
      <p class="boot-hint">首次使用需在 backend 目录执行：python scripts/train_models.py</p>
      <el-button class="ghost-btn" size="small" :icon="Refresh" @click="load">重新加载</el-button>
    </div>

    <template v-else>
      <section class="pipeline">
        <div v-for="(step, index) in pipeline" :key="step.key" class="pipeline-step">
          <span class="step-index">{{ String(index + 1).padStart(2, '0') }}</span>
          <div class="step-body">
            <span class="step-title">{{ step.title }}</span>
            <span class="step-detail">{{ step.detail }}</span>
          </div>
          <span v-if="index < pipeline.length - 1" class="step-arrow">›</span>
        </div>
      </section>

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

      <section class="block-title">
        <span class="block-index">01</span>
        <h2>探索性数据分析 EDA</h2>
        <span class="block-note">pandas：describe / groupby / corr</span>
      </section>
      <section class="grid-half">
        <article class="panel">
          <div class="panel-head">
            <h2>毕业去向结构</h2>
            <span>签约就业 / 升学 / 灵活就业 / 未落实</span>
          </div>
          <div ref="statusRef" class="chart chart-lg"></div>
        </article>
        <article class="panel">
          <div class="panel-head">
            <h2>分专业落实率与平均月薪</h2>
            <span>2021–2025 届合计 · {{ majorCount }} 个专业</span>
          </div>
          <div ref="majorRef" class="chart chart-lg"></div>
        </article>
      </section>
      <section class="grid-half">
        <article class="panel">
          <div class="panel-head">
            <h2>相关系数矩阵</h2>
            <span>Pearson · 成对完整样本</span>
          </div>
          <div ref="corrRef" class="chart"></div>
        </article>
        <article class="panel">
          <div class="panel-head">
            <h2>月薪分布</h2>
            <span>签约就业者 · 均值 {{ fmt(eda.numeric_summary?.[0]?.mean) }} 元 / 中位数 {{ fmt(eda.numeric_summary?.[0]?.median) }} 元</span>
          </div>
          <div ref="salaryRef" class="chart"></div>
        </article>
      </section>

      <section class="block-title">
        <span class="block-index">02</span>
        <h2>K-Means 人群画像</h2>
        <span class="block-note">scikit-learn：KMeans / silhouette_score / PCA</span>
      </section>
      <section class="grid-main">
        <article class="panel">
          <div class="panel-head">
            <h2>K 值选择依据</h2>
            <span>轮廓系数越高越好，K ∈ [2, 5]</span>
          </div>
          <div ref="kRef" class="chart"></div>
        </article>
        <article class="panel">
          <div class="panel-head">
            <h2>PCA 二维投影</h2>
            <span>样本共 {{ fmt(cluster.sample_size) }} 人 · 按簇抽样展示</span>
          </div>
          <div ref="pcaRef" class="chart"></div>
        </article>
      </section>
      <section class="grid-main">
        <article class="panel">
          <div class="panel-head">
            <h2>簇画像雷达</h2>
            <span>五个维度归一化到 0–100</span>
          </div>
          <div ref="radarRef" class="chart"></div>
        </article>
        <article class="panel cluster-panel">
          <div class="panel-head">
            <h2>人群画像卡</h2>
            <span>轮廓系数 {{ num(cluster.silhouette, 3) }} · K={{ cluster.k }}</span>
          </div>
          <div class="cluster-list">
            <article
              v-for="item in cluster.clusters"
              :key="item.cluster"
              class="cluster-card"
              :style="{ '--cluster-color': clusterColor(item.label) }"
            >
              <div class="cluster-card-top">
                <span class="cluster-name">{{ item.label }}</span>
                <span class="cluster-size">{{ fmt(item.size) }} 人 · {{ item.ratio }}%</span>
              </div>
              <div class="cluster-meta">
                <span>就业率 {{ item.employment_ratio }}%</span>
                <span>升学率 {{ item.study_ratio }}%</span>
                <span>均薪 {{ item.avg_salary ? fmt(item.avg_salary) + ' 元' : '—' }}</span>
              </div>
              <div class="cluster-foot">主导行业：{{ industryText(item) }} · 主要去向：{{ regionText(item) }}</div>
            </article>
          </div>
        </article>
      </section>

      <section class="block-title">
        <span class="block-index">03</span>
        <h2>分类模型与评估</h2>
        <span class="block-note">scikit-learn：LogisticRegression / DecisionTree / KNN</span>
      </section>
      <section class="grid-main">
        <article class="panel">
          <div class="panel-head">
            <h2>薪资档位三分类 · 模型对比</h2>
            <span>最佳模型 {{ classification.best_model_name }} · 测试集 {{ pct(classification.models?.find((m) => m.key === classification.best_model)?.test_accuracy) }}</span>
          </div>
          <div ref="modelsRef" class="chart chart-lg"></div>
        </article>
        <article class="panel">
          <div class="panel-head">
            <h2>混淆矩阵</h2>
            <span>{{ classification.best_model_name }} · 测试集 {{ classification.test_size }} 条</span>
          </div>
          <div ref="confusionRef" class="chart chart-lg"></div>
        </article>
      </section>
      <section class="grid-main">
        <article class="panel">
          <div class="panel-head">
            <h2>特征重要性 Top 10</h2>
            <span>决策树基尼重要性</span>
          </div>
          <div ref="importanceRef" class="chart"></div>
        </article>
        <article class="panel status-panel">
          <div class="panel-head">
            <h2>对照任务：就业状态四分类</h2>
            <span class="warn-text">负结果 · 仅入学侧特征</span>
          </div>
          <p class="status-intro">
            仅用届别 + 专业预测四类就业状态，检验特征信息量的上限。专业间落实率仅相差约 3 个百分点，
            模型接近随机水平——该负结果本身即为结论。
          </p>
          <div class="mini-table">
            <div class="mini-row mini-head">
              <span>模型</span>
              <span>CV 准确率</span>
              <span>CV macro-F1</span>
              <span>测试准确率</span>
            </div>
            <div v-for="model in statusClassification.models" :key="model.key" class="mini-row">
              <span>{{ model.name }}</span>
              <span>{{ pct(model.cv_accuracy) }}</span>
              <span>{{ num(model.cv_f1_macro, 3) }}</span>
              <span>{{ pct(model.test_accuracy) }}</span>
            </div>
          </div>
          <p class="status-baseline">多数类基线（全预测签约就业）：{{ pct(overview.status_baseline) }}</p>
          <p class="status-note">{{ statusClassification.notes?.[1] }}</p>
        </article>
      </section>

      <section class="block-title">
        <span class="block-index">04</span>
        <h2>Apriori 关联规则</h2>
        <span class="block-note">自实现逐层剪枝 · 支持度 / 置信度 / 提升度</span>
      </section>
      <section class="panel rule-panel">
        <div class="panel-head">
          <h2>强关联规则 Top {{ association.rules?.length || 0 }}</h2>
          <span>
            min_support={{ association.params?.min_support }} · min_confidence={{ association.params?.min_confidence }} ·
            min_lift={{ association.params?.min_lift }} · 命中 {{ association.rule_count }} 条
          </span>
        </div>
        <div class="rule-table">
          <div class="rule-row rule-head">
            <span>前件（IF）</span>
            <span>后件（THEN）</span>
            <span>支持度</span>
            <span>置信度</span>
            <span>提升度</span>
          </div>
          <div v-for="(rule, index) in association.rules" :key="index" class="rule-row">
            <span class="rule-antecedent">
              <em v-for="item in rule.antecedent" :key="item">{{ item }}</em>
            </span>
            <span><em class="consequent">{{ rule.consequent }}</em></span>
            <span>{{ (rule.support * 100).toFixed(1) }}%</span>
            <span>{{ (rule.confidence * 100).toFixed(1) }}%</span>
            <span class="lift-value">{{ rule.lift.toFixed(2) }}</span>
          </div>
        </div>
        <p class="rule-note">{{ association.note }}；样本 {{ fmt(association.sample_size) }} 条就业事务。</p>
      </section>

      <section class="block-title">
        <span class="block-index">05</span>
        <h2>方法与代码说明</h2>
        <span class="block-note">对应个人技术报告的算法章节</span>
      </section>
      <section class="method-grid">
        <article v-for="card in methodCards" :key="card.key" class="method-card">
          <div class="method-top">
            <h3>{{ card.title }}</h3>
            <span class="method-lib">{{ card.library }}</span>
          </div>
          <p class="method-goal">{{ card.goal }}</p>
          <div class="method-block">
            <span class="method-label">输入</span>
            <p>{{ card.inputs }}</p>
          </div>
          <div class="method-block">
            <span class="method-label">关键 API</span>
            <p class="api-list"><code v-for="api in card.api" :key="api">{{ api }}</code></p>
          </div>
          <div class="method-block">
            <span class="method-label">参数</span>
            <p class="param-list"><span v-for="param in card.params" :key="param">{{ param }}</span></p>
          </div>
          <div class="method-metrics">
            <span v-for="metric in card.metrics" :key="metric">{{ metric }}</span>
          </div>
          <p class="method-conclusion">{{ card.conclusion }}</p>
        </article>
      </section>

      <section class="panel snippet-panel">
        <div class="panel-head">
          <h2>核心代码片段</h2>
          <span>由训练脚本源码自动抽取，保证与真实实现一致</span>
        </div>
        <el-collapse v-model="activeSnippets" class="snippet-collapse">
          <el-collapse-item v-for="item in snippetItems" :key="item.key" :name="item.key" :title="item.title">
            <pre class="code-block"><code>{{ item.code }}</code></pre>
          </el-collapse-item>
        </el-collapse>
      </section>

      <section class="panel note-panel">
        <div class="panel-head">
          <h2>数据与口径说明</h2>
          <span class="mock-text">模拟构造</span>
        </div>
        <div class="note-grid">
          <div>
            <h4>数据来源与口径</h4>
            <ul class="note-list">
              <li>数据为按公开就业质量报告统计特征构造的<strong>模拟数据集</strong>，不是真实毕业生记录。</li>
              <li>样本：{{ overview.sample_size?.toLocaleString('zh-CN') }} 条明细，{{ overview.grade_span?.[0] }}–{{ overview.grade_span?.[1] }} 届 × {{ overview.major_count }} 个专业，经 V5 清洗后入库。</li>
              <li>模型为<strong>教学级轻量算法演示</strong>，不表述为生产级预测模型；评估来自离线训练，页面不实时重训。</li>
              <li>所有页面数字来自 algorithm_result.json，前端不手写常量。</li>
            </ul>
          </div>
          <div>
            <h4>特征与排除字段</h4>
            <ul class="note-list">
              <li v-for="field in overview.feature_catalog" :key="field.name">
                <strong>{{ field.label }}</strong>（{{ field.type }}）：{{ field.handling }}
              </li>
            </ul>
          </div>
          <div>
            <h4>为什么排除这些字段</h4>
            <ul class="note-list">
              <li v-for="field in overview.excluded_fields" :key="field.name">
                <strong>{{ field.name }}</strong>：{{ field.reason }}
              </li>
            </ul>
          </div>
          <div>
            <h4>环境与复现</h4>
            <ul class="note-list">
              <li>Python {{ meta.python_version }} · random_state={{ meta.random_state }}</li>
              <li v-for="lib in overview.libraries" :key="lib.name">{{ lib.name }} {{ lib.version }}</li>
              <li>复现命令：<code class="inline-code">cd backend &amp;&amp; python scripts/train_models.py</code></li>
              <li>训练耗时 {{ meta.duration_seconds }} 秒，结果幂等覆盖。</li>
            </ul>
          </div>
        </div>
        <div class="source-line">
          数据批次 {{ meta.source_file }} · 共 {{ fmt(meta.source_rows) }} 条明细 · 结果文件 data/alumni/algorithm_result.json
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { FullScreen, Refresh, TrendCharts } from '@element-plus/icons-vue'
import { getAlgorithmAll } from '@/api/algorithm'

const router = useRouter()
const screenRef = ref(null)
const statusRef = ref(null)
const majorRef = ref(null)
const corrRef = ref(null)
const salaryRef = ref(null)
const kRef = ref(null)
const pcaRef = ref(null)
const radarRef = ref(null)
const modelsRef = ref(null)
const confusionRef = ref(null)
const importanceRef = ref(null)

const data = ref(null)
const loading = ref(false)
const error = ref('')
const activeSnippets = ref(['cluster'])

const accentColors = ['#38bdf8', '#34d399', '#fbbf24', '#a78bfa', '#f472b6', '#22d3ee']
const STATUS_COLORS = {
  employed: '#38bdf8',
  further_study: '#34d399',
  flexible: '#fbbf24',
  unemployed: '#f472b6',
}
const LEVEL_COLORS = ['#f472b6', '#38bdf8', '#34d399']
const tooltipStyle = {
  backgroundColor: 'rgba(8, 22, 42, 0.94)',
  borderColor: 'rgba(56, 189, 248, 0.35)',
  textStyle: { color: '#e2e8f0', fontSize: 12 },
}
const SNIPPET_TITLES = {
  eda: 'EDA 描述统计与相关矩阵 · build_eda()',
  features: '聚类特征矩阵构造 · build_cluster_matrix()',
  cluster: 'K-Means 聚类与画像 · run_kmeans()',
  salary: '薪资档位分类与评估 · train_salary_models()',
  status: '就业状态对照任务 · train_status_models()',
  association: 'Apriori 关联规则 · mine_association_rules()',
}

const charts = {}
let resizeObserver = null

const meta = computed(() => data.value?.meta || {})
const overview = computed(() => data.value?.overview || {})
const eda = computed(() => data.value?.features || {})
const cluster = computed(() => data.value?.cluster || {})
const classification = computed(() => data.value?.classification || {})
const statusClassification = computed(() => data.value?.status_classification || {})
const association = computed(() => data.value?.association || {})
const pipeline = computed(() => overview.value.pipeline || [])
const methodCards = computed(() => data.value?.method?.cards || [])
const majorCount = computed(() => eda.value.major_employment?.length || 0)

const snippetItems = computed(() =>
  Object.entries(data.value?.code_snippets || {}).map(([key, code]) => ({
    key,
    title: SNIPPET_TITLES[key] || key,
    code,
  }))
)

const subtitle = computed(() => {
  if (!data.value) return ''
  const span = overview.value.grade_span || []
  return `${span[0]}–${span[1]} 届 · ${fmt(overview.value.sample_size)} 条模拟明细 · ${overview.value.major_count} 个专业 · 离线训练，页面只读`
})

const kpiCards = computed(() => {
  const o = overview.value
  const libs = o.libraries || []
  const sklearn = libs.find((item) => item.name === 'scikit-learn')?.version || '—'
  return [
    {
      label: '样本规模',
      value: fmt(o.sample_size),
      unit: '条',
      foot: `${o.grade_span?.[0]}–${o.grade_span?.[1]} 届 · ${o.major_count} 个专业`,
    },
    {
      label: '聚类簇数',
      value: o.clusters ?? '—',
      unit: '簇',
      foot: `轮廓系数 ${num(o.silhouette, 3)} · K 2–5 择优`,
    },
    {
      label: '薪资档位准确率',
      value: o.best_accuracy != null ? (o.best_accuracy * 100).toFixed(1) : '—',
      unit: '%',
      foot: `${o.best_model || '—'} · 随机基线 33.3%`,
    },
    {
      label: 'macro-F1',
      value: num(o.best_f1_macro, 3),
      unit: '',
      foot: '薪资档位三分类 · 测试集',
    },
    {
      label: '关联规则',
      value: fmt(o.rule_count),
      unit: '条',
      foot: `提升度 ≥ ${association.value.params?.min_lift ?? '—'} · 展示 Top 18`,
    },
    {
      label: '特征与依赖',
      value: o.feature_count ?? '—',
      unit: '项',
      foot: `pandas ${libs.find((item) => item.name === 'pandas')?.version || '—'} · sklearn ${sklearn}`,
    },
  ]
})

function fmt(value) {
  return Number(value || 0).toLocaleString('zh-CN')
}

function num(value, digits = 2) {
  if (value == null || Number.isNaN(Number(value))) return '—'
  return Number(value).toFixed(digits)
}

function pct(value) {
  if (value == null) return '—'
  return `${(Number(value) * 100).toFixed(1)}%`
}

function clusterColor(label = '') {
  if (label.includes('升学')) return '#34d399'
  if (label.includes('待落实')) return '#f472b6'
  if (label.includes('高薪')) return '#fbbf24'
  return '#38bdf8'
}

function prettyFeature(name) {
  const matched = String(name).match(/^(专业|地区|行业)_(.+)$/)
  if (matched) return `${matched[1]}：${matched[2]}`
  return name
}

function industryText(item) {
  if (item.top_industry === '未就业') return '未就业'
  if (item.top_industry === '其他') return `其他（灵活就业）${item.top_industry_ratio}%`
  return `${item.top_industry} ${item.top_industry_ratio}%`
}

function regionText(item) {
  return item.top_region && item.top_region !== '未就业/未知' ? item.top_region : '—'
}

function shortMajor(value) {
  return {
    '数据科学与大数据技术': '数据科学',
    信息管理与信息系统: '信管',
    计算机科学与技术: '计科',
    软件工程: '软件',
    网络工程: '网工',
    人工智能: '人工智能',
  }[value] || value
}

async function load() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    data.value = await getAlgorithmAll()
    await nextTick()
    renderCharts()
  } catch (e) {
    if (!data.value) error.value = '算法结果加载失败，请确认后端已启动、训练脚本已执行。'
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
  renderStatus()
  renderMajor()
  renderCorrelation()
  renderSalaryHistogram()
  renderKSelection()
  renderPca()
  renderRadar()
  renderModels()
  renderConfusion()
  renderImportance()
}

function renderStatus() {
  const chart = getChart('status', statusRef.value)
  const items = eda.value.status_distribution || []
  if (!chart) return
  chart.setOption(
    {
      tooltip: {
        trigger: 'item',
        ...tooltipStyle,
        formatter: (param) => `${param.marker}${param.name}：${fmt(param.value)} 人（${param.percent}%）`,
      },
      legend: {
        bottom: 4,
        itemWidth: 10,
        itemHeight: 8,
        itemGap: 14,
        textStyle: { color: '#94a3b8', fontSize: 11 },
      },
      series: [
        {
          type: 'pie',
          radius: ['44%', '68%'],
          center: ['50%', '44%'],
          avoidLabelOverlap: true,
          itemStyle: { borderColor: 'rgba(6, 20, 40, 0.9)', borderWidth: 2 },
          label: {
            color: '#cbd5e1',
            fontSize: 11,
            lineHeight: 16,
            formatter: (param) => `${param.name}\n${Number(param.percent).toFixed(1)}%`,
          },
          labelLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.4)' } },
          emphasis: { scale: true, scaleSize: 6 },
          data: items.map((item) => ({
            name: item.name,
            value: item.count,
            itemStyle: { color: STATUS_COLORS[item.key] || '#38bdf8' },
          })),
        },
      ],
    },
    true
  )
}

function renderMajor() {
  const chart = getChart('major', majorRef.value)
  const items = eda.value.major_employment || []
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
            `样本：${item.sample} 人`,
            `落实率：${item.placement_rate}%`,
            `签约就业率：${item.employment_rate}% · 升学率：${item.study_rate}%`,
            `对口率：${item.relevance_rate}% · 平均月薪：${fmt(item.avg_salary)} 元`,
          ].join('<br/>')
        },
      },
      legend: {
        top: 0,
        right: 6,
        itemWidth: 12,
        itemHeight: 7,
        textStyle: { color: '#94a3b8', fontSize: 11 },
      },
      grid: { left: 44, right: 56, top: 40, bottom: 54 },
      xAxis: {
        type: 'category',
        data: items.map((item) => shortMajor(item.major)),
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 11, interval: 0 },
      },
      yAxis: [
        {
          type: 'value',
          name: '%',
          min: 0,
          max: 100,
          nameTextStyle: { color: '#64748b', fontSize: 10 },
          axisLabel: { color: '#64748b', fontSize: 10 },
          splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
        },
        {
          type: 'value',
          name: '元',
          min: 4000,
          max: 9000,
          nameTextStyle: { color: '#64748b', fontSize: 10 },
          axisLabel: { color: '#64748b', fontSize: 10 },
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: '落实率',
          type: 'bar',
          barWidth: 18,
          data: items.map((item) => item.placement_rate),
          itemStyle: {
            borderRadius: [4, 4, 0, 0],
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#38bdf8' },
              { offset: 1, color: 'rgba(56, 189, 248, 0.24)' },
            ]),
          },
        },
        {
          name: '平均月薪',
          type: 'line',
          yAxisIndex: 1,
          smooth: true,
          symbol: 'circle',
          symbolSize: 7,
          data: items.map((item) => item.avg_salary),
          lineStyle: { color: '#fbbf24', width: 2, type: 'dashed' },
          itemStyle: { color: '#fbbf24' },
        },
      ],
    },
    true
  )
}

function renderCorrelation() {
  const chart = getChart('corr', corrRef.value)
  const corr = eda.value.correlation || {}
  const variables = corr.variables || []
  const matrix = corr.matrix || []
  if (!chart) return
  const points = []
  matrix.forEach((row, y) => {
    row.forEach((value, x) => {
      points.push([x, y, value == null ? 0 : value])
    })
  })
  chart.setOption(
    {
      tooltip: {
        ...tooltipStyle,
        formatter: (param) => `${variables[param.value[1]]} × ${variables[param.value[0]]}：${param.value[2]}`,
      },
      grid: { left: 82, right: 18, top: 18, bottom: 74 },
      xAxis: {
        type: 'category',
        data: variables,
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 10, interval: 0, rotate: 22 },
      },
      yAxis: {
        type: 'category',
        data: variables,
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 10 },
      },
      visualMap: {
        min: -1,
        max: 1,
        calculable: false,
        orient: 'horizontal',
        left: 'center',
        bottom: 6,
        itemWidth: 10,
        itemHeight: 70,
        textStyle: { color: '#64748b', fontSize: 10 },
        inRange: { color: ['#f472b6', '#0b1e37', '#38bdf8'] },
      },
      series: [
        {
          type: 'heatmap',
          data: points,
          label: { show: true, color: '#e2e8f0', fontSize: 10, formatter: (param) => param.value[2] },
          itemStyle: { borderColor: 'rgba(6, 20, 40, 0.85)', borderWidth: 1 },
          emphasis: { itemStyle: { shadowBlur: 8, shadowColor: 'rgba(56, 189, 248, 0.45)' } },
        },
      ],
    },
    true
  )
}

function renderSalaryHistogram() {
  const chart = getChart('salary', salaryRef.value)
  const histogram = eda.value.salary_histogram || {}
  if (!chart) return
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        ...tooltipStyle,
        formatter: (params) => `${params[0]?.axisValue} 元：${fmt(params[0]?.value)} 人`,
      },
      grid: { left: 42, right: 18, top: 24, bottom: 34 },
      xAxis: {
        type: 'category',
        data: histogram.labels || [],
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 10, interval: 0 },
      },
      yAxis: {
        type: 'value',
        name: '人',
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLabel: { color: '#64748b', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
      },
      series: [
        {
          type: 'bar',
          barWidth: '52%',
          data: histogram.data || [],
          itemStyle: {
            borderRadius: [4, 4, 0, 0],
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#a78bfa' },
              { offset: 1, color: 'rgba(167, 139, 250, 0.2)' },
            ]),
          },
        },
      ],
    },
    true
  )
}

function renderKSelection() {
  const chart = getChart('k', kRef.value)
  const selection = cluster.value.k_selection || []
  const bestK = cluster.value.k
  if (!chart) return
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        ...tooltipStyle,
        formatter: (params) => `K = ${params[0]?.axisValue}：轮廓系数 ${params[0]?.value}`,
      },
      grid: { left: 46, right: 22, top: 30, bottom: 32 },
      xAxis: {
        type: 'category',
        data: selection.map((item) => `K=${item.k}`),
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 11 },
      },
      yAxis: {
        type: 'value',
        name: '轮廓系数',
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLabel: { color: '#64748b', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
      },
      series: [
        {
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 9,
          data: selection.map((item) => ({
            value: item.silhouette,
            itemStyle: {
              color: item.k === bestK ? '#fbbf24' : '#38bdf8',
              borderColor: item.k === bestK ? '#fde68a' : 'transparent',
              borderWidth: item.k === bestK ? 3 : 0,
            },
          })),
          lineStyle: { color: '#38bdf8', width: 2 },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(56, 189, 248, 0.24)' },
              { offset: 1, color: 'rgba(56, 189, 248, 0.02)' },
            ]),
          },
          markPoint: {
            symbol: 'pin',
            symbolSize: 42,
            itemStyle: { color: '#fbbf24' },
            label: { color: '#0b1e37', fontSize: 10, fontWeight: 700, formatter: `K=${bestK}` },
            data: [{ coord: [`K=${bestK}`, Number(cluster.value.silhouette)] }],
          },
        },
      ],
    },
    true
  )
}

function renderPca() {
  const chart = getChart('pca', pcaRef.value)
  const points = cluster.value.points || []
  const profiles = cluster.value.clusters || []
  const explained = cluster.value.pca_explained || [0, 0]
  if (!chart) return
  const series = profiles.map((profile) => ({
    name: profile.label,
    type: 'scatter',
    symbolSize: 6,
    itemStyle: { color: clusterColor(profile.label), opacity: 0.72 },
    emphasis: { scale: 1.6, itemStyle: { opacity: 1 } },
    data: points
      .filter((point) => point.cluster === profile.cluster)
      .map((point) => ({
        value: [point.x, point.y],
        salary: point.salary,
        status: point.status,
      })),
  }))
  chart.setOption(
    {
      tooltip: {
        ...tooltipStyle,
        formatter: (param) => {
          const item = param.data || {}
          return [
            `<b>${param.seriesName}</b>`,
            `就业状态：${item.status || '—'}`,
            `月薪：${item.salary ? fmt(item.salary) + ' 元' : '—'}`,
            `PC1 ${param.value[0]} · PC2 ${param.value[1]}`,
          ].join('<br/>')
        },
      },
      legend: {
        top: 0,
        right: 4,
        itemWidth: 10,
        itemHeight: 7,
        textStyle: { color: '#94a3b8', fontSize: 10 },
        data: profiles.map((profile) => profile.label),
      },
      grid: { left: 52, right: 20, top: 40, bottom: 42 },
      xAxis: {
        type: 'value',
        name: `PC1（${(explained[0] * 100).toFixed(1)}%）`,
        nameLocation: 'middle',
        nameGap: 26,
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLabel: { color: '#475569', fontSize: 9 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.08)' } },
      },
      yAxis: {
        type: 'value',
        name: `PC2（${(explained[1] * 100).toFixed(1)}%）`,
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLabel: { color: '#475569', fontSize: 9 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.08)' } },
      },
      series,
    },
    true
  )
}

function renderRadar() {
  const chart = getChart('radar', radarRef.value)
  const radar = cluster.value.radar || {}
  const dimensions = radar.dimensions || []
  const series = radar.series || []
  if (!chart) return
  chart.setOption(
    {
      tooltip: { ...tooltipStyle },
      legend: {
        bottom: 0,
        itemWidth: 10,
        itemHeight: 8,
        textStyle: { color: '#94a3b8', fontSize: 10 },
      },
      radar: {
        center: ['50%', '48%'],
        radius: '62%',
        indicator: dimensions.map((name) => ({ name, max: 100 })),
        axisName: { color: '#94a3b8', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
        splitArea: { areaStyle: { color: ['rgba(15, 41, 74, 0.25)', 'rgba(8, 24, 44, 0.2)'] } },
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.16)' } },
      },
      series: [
        {
          type: 'radar',
          symbolSize: 4,
          data: series.map((item) => ({
            name: item.label,
            value: item.values,
            lineStyle: { color: clusterColor(item.label), width: 2 },
            itemStyle: { color: clusterColor(item.label) },
            areaStyle: { color: clusterColor(item.label), opacity: 0.12 },
          })),
        },
      ],
    },
    true
  )
}

function renderModels() {
  const chart = getChart('models', modelsRef.value)
  const models = classification.value.models || []
  if (!chart) return
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        ...tooltipStyle,
        formatter: (params) => {
          const model = models[params[0]?.dataIndex ?? 0]
          if (!model) return ''
          return [
            `<b>${model.name}</b>`,
            `交叉验证准确率：${pct(model.cv_accuracy)}`,
            `交叉验证 macro-F1：${num(model.cv_f1_macro, 3)}`,
            `测试集准确率：${pct(model.test_accuracy)}`,
            `测试集 macro-F1：${num(model.test_f1_macro, 3)}`,
            `<span style="color:#64748b">${model.params}</span>`,
          ].join('<br/>')
        },
      },
      legend: {
        top: 0,
        right: 6,
        itemWidth: 12,
        itemHeight: 7,
        textStyle: { color: '#94a3b8', fontSize: 11 },
      },
      grid: { left: 48, right: 20, top: 42, bottom: 34 },
      xAxis: {
        type: 'category',
        data: models.map((model) => model.name),
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 11 },
      },
      yAxis: {
        type: 'value',
        name: '%',
        max: 60,
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLabel: { color: '#64748b', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
      },
      series: [
        {
          name: '交叉验证准确率',
          type: 'bar',
          barWidth: 20,
          data: models.map((model) => (model.cv_accuracy * 100).toFixed(1)),
          itemStyle: { color: '#38bdf8', borderRadius: [4, 4, 0, 0] },
          label: { show: true, position: 'top', color: '#bae6fd', fontSize: 10, formatter: '{c}%' },
        },
        {
          name: '交叉验证 macro-F1',
          type: 'bar',
          barWidth: 20,
          data: models.map((model) => (model.cv_f1_macro * 100).toFixed(1)),
          itemStyle: { color: '#a78bfa', borderRadius: [4, 4, 0, 0] },
          label: { show: true, position: 'inside', color: '#0b1e37', fontSize: 9, fontWeight: 600, formatter: '{c}%' },
        },
      ],
    },
    true
  )
}

function renderConfusion() {
  const chart = getChart('confusion', confusionRef.value)
  const matrixInfo = classification.value.confusion_matrix || {}
  const labels = matrixInfo.label_names || []
  const matrix = matrixInfo.matrix || []
  if (!chart) return
  const points = []
  let maxValue = 0
  matrix.forEach((row, y) => {
    row.forEach((value, x) => {
      points.push([x, y, value])
      maxValue = Math.max(maxValue, value)
    })
  })
  chart.setOption(
    {
      tooltip: {
        ...tooltipStyle,
        formatter: (param) =>
          `实际：${labels[param.value[1]]}<br/>预测：${labels[param.value[0]]}<br/>样本：${param.value[2]} 条`,
      },
      grid: { left: 76, right: 82, top: 18, bottom: 56 },
      xAxis: {
        type: 'category',
        name: '预测',
        nameLocation: 'middle',
        nameGap: 28,
        data: labels,
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.25)' } },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 10, interval: 0 },
      },
      yAxis: {
        type: 'category',
        name: '实际',
        data: labels,
        nameTextStyle: { color: '#64748b', fontSize: 10 },
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: '#94a3b8', fontSize: 10 },
      },
      visualMap: {
        min: 0,
        max: Math.max(maxValue, 1),
        calculable: false,
        orient: 'vertical',
        right: 8,
        top: 'middle',
        itemWidth: 10,
        itemHeight: 70,
        textStyle: { color: '#64748b', fontSize: 10 },
        inRange: { color: ['#0b1e37', '#155e8a', '#38bdf8'] },
      },
      series: [
        {
          type: 'heatmap',
          data: points,
          label: { show: true, color: '#f1f5f9', fontSize: 12, fontWeight: 600 },
          itemStyle: { borderColor: 'rgba(6, 20, 40, 0.9)', borderWidth: 2 },
        },
      ],
    },
    true
  )
}

function renderImportance() {
  const chart = getChart('importance', importanceRef.value)
  const items = (classification.value.feature_importance || []).slice().reverse()
  if (!chart) return
  chart.setOption(
    {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        ...tooltipStyle,
        formatter: (params) => `${params[0]?.axisValue}：重要性 ${params[0]?.value}`,
      },
      grid: { left: 132, right: 30, top: 16, bottom: 24 },
      xAxis: {
        type: 'value',
        axisLabel: { color: '#64748b', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(148, 163, 184, 0.1)' } },
      },
      yAxis: {
        type: 'category',
        data: items.map((item) => prettyFeature(item.name)),
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: '#cbd5e1', fontSize: 10 },
      },
      series: [
        {
          type: 'bar',
          barWidth: 11,
          data: items.map((item) => item.importance),
          itemStyle: {
            borderRadius: [0, 4, 4, 0],
            color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
              { offset: 0, color: 'rgba(56, 189, 248, 0.35)' },
              { offset: 1, color: '#38bdf8' },
            ]),
          },
          label: { show: true, position: 'right', color: '#7dd3fc', fontSize: 9, formatter: '{c}' },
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
.mining-screen {
  position: relative;
  min-height: calc(100vh - 108px);
  padding: 18px 20px 28px;
  border-radius: 16px;
  color: #e2e8f0;
  background:
    radial-gradient(circle at 10% 4%, rgba(56, 189, 248, 0.16), transparent 40%),
    radial-gradient(circle at 90% 0%, rgba(167, 139, 250, 0.15), transparent 38%),
    radial-gradient(circle at 50% 100%, rgba(14, 116, 144, 0.18), transparent 55%),
    linear-gradient(160deg, #071426 0%, #0a1b33 48%, #071629 100%);
  overflow: hidden;
}

.mining-screen:fullscreen {
  min-height: 100vh;
  padding: 24px;
  overflow-y: auto;
  border-radius: 0;
}

.mining-screen::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(56, 189, 248, 0.04) 1px, transparent 1px),
    linear-gradient(90deg, rgba(56, 189, 248, 0.04) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(circle at 50% 0%, #000 18%, transparent 76%);
  pointer-events: none;
}

.screen-head,
.pipeline,
.kpi-grid,
.grid-half,
.grid-main,
.block-title,
.rule-panel,
.method-grid,
.snippet-panel,
.note-panel {
  position: relative;
  z-index: 1;
}

.screen-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}

.head-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.head-mark {
  width: 6px;
  height: 44px;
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

.mining-screen :deep(.ghost-btn) {
  background: rgba(10, 28, 52, 0.85);
  border-color: rgba(56, 189, 248, 0.28);
  color: #bae6fd;
  font-size: 12px;
}

.mining-screen :deep(.ghost-btn:hover) {
  border-color: rgba(56, 189, 248, 0.6);
  color: #e0f2fe;
}

.boot-loading,
.boot-error {
  position: relative;
  z-index: 1;
  padding: 70px 24px;
  text-align: center;
  color: #94a3b8;
}

.boot-error p {
  margin-bottom: 10px;
  font-size: 13px;
}

.boot-hint {
  color: #64748b;
  font-size: 12px;
  margin-bottom: 18px;
}

/* 流程时间线 */
.pipeline {
  display: flex;
  align-items: stretch;
  gap: 6px;
  padding: 12px 14px;
  margin-bottom: 14px;
  border-radius: 12px;
  border: 1px solid rgba(56, 189, 248, 0.14);
  background: linear-gradient(120deg, rgba(11, 30, 55, 0.92), rgba(7, 20, 38, 0.86));
  overflow-x: auto;
}

.pipeline-step {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  min-width: 118px;
  padding: 4px 8px;
  border-radius: 8px;
}

.step-index {
  font-size: 10px;
  color: #38bdf8;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.5px;
}

.step-body {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.step-title {
  font-size: 12px;
  color: #dbeafe;
  font-weight: 600;
  white-space: nowrap;
}

.step-detail {
  font-size: 10px;
  color: #64748b;
  line-height: 1.3;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.step-arrow {
  color: rgba(56, 189, 248, 0.5);
  font-size: 16px;
  margin-left: auto;
}

/* KPI */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}

.kpi-card {
  position: relative;
  padding: 13px 15px 11px;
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
  font-size: 26px;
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

/* 分区标题 */
.block-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 20px 0 10px;
}

.block-index {
  font-size: 11px;
  color: #38bdf8;
  border: 1px solid rgba(56, 189, 248, 0.35);
  border-radius: 6px;
  padding: 2px 6px;
  letter-spacing: 1px;
  font-variant-numeric: tabular-nums;
}

.block-title h2 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: #dbeafe;
  letter-spacing: 0.5px;
}

.block-note {
  font-size: 11px;
  color: #64748b;
}

/* 布局 */
.grid-half {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}

.grid-main {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr);
  gap: 12px;
  margin-bottom: 12px;
}

.panel {
  position: relative;
  padding: 12px 14px 8px;
  border-radius: 12px;
  border: 1px solid rgba(56, 189, 248, 0.14);
  background: linear-gradient(165deg, rgba(11, 30, 55, 0.92), rgba(7, 20, 38, 0.88));
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03), 0 10px 30px rgba(2, 10, 24, 0.32);
  min-width: 0;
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
  white-space: nowrap;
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
  overflow: hidden;
  text-overflow: ellipsis;
}

.warn-text {
  color: #fbbf24 !important;
}

.mock-text {
  color: #fbbf24 !important;
}

.chart {
  width: 100%;
  height: 300px;
}

.chart-lg {
  height: 330px;
}

/* 聚类画像卡 */
.cluster-panel {
  display: flex;
  flex-direction: column;
}

.cluster-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 6px;
  overflow-y: auto;
}

.cluster-card {
  padding: 9px 11px;
  border-radius: 9px;
  border: 1px solid rgba(56, 189, 248, 0.12);
  border-left: 3px solid var(--cluster-color);
  background: linear-gradient(120deg, rgba(15, 41, 74, 0.55), rgba(8, 24, 44, 0.4));
}

.cluster-card-top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}

.cluster-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--cluster-color);
  letter-spacing: 0.5px;
}

.cluster-size {
  font-size: 11px;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
}

.cluster-meta {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 4px;
  font-size: 11px;
  color: #7c93b3;
}

.cluster-foot {
  margin-top: 3px;
  font-size: 10px;
  color: #64748b;
}

/* 对照任务 */
.status-panel {
  display: flex;
  flex-direction: column;
}

.status-intro {
  margin: 6px 0 10px;
  font-size: 11px;
  line-height: 1.7;
  color: #8aa4c4;
}

.mini-table {
  border: 1px solid rgba(56, 189, 248, 0.12);
  border-radius: 8px;
  overflow: hidden;
}

.mini-row {
  display: grid;
  grid-template-columns: 1.1fr repeat(3, 1fr);
  gap: 6px;
  padding: 6px 9px;
  font-size: 11px;
  color: #cbd5e1;
  font-variant-numeric: tabular-nums;
  border-top: 1px solid rgba(56, 189, 248, 0.08);
}

.mini-row:first-child {
  border-top: none;
}

.mini-head {
  background: rgba(15, 41, 74, 0.55);
  color: #7c93b3;
  font-size: 10px;
  letter-spacing: 0.4px;
}

.mini-row span:not(:first-child) {
  text-align: right;
}

.status-baseline {
  margin: 9px 0 0;
  font-size: 11px;
  color: #fbbf24;
}

.status-note {
  margin: 6px 0 4px;
  font-size: 10px;
  line-height: 1.65;
  color: #64748b;
}

/* 关联规则表 */
.rule-panel {
  margin-bottom: 12px;
  padding-bottom: 12px;
}

.rule-table {
  margin-top: 8px;
  border: 1px solid rgba(56, 189, 248, 0.12);
  border-radius: 8px;
  overflow: hidden;
}

.rule-row {
  display: grid;
  grid-template-columns: minmax(0, 2.4fr) minmax(0, 1.4fr) 0.7fr 0.7fr 0.7fr;
  gap: 10px;
  align-items: center;
  padding: 7px 12px;
  font-size: 11px;
  color: #cbd5e1;
  border-top: 1px solid rgba(56, 189, 248, 0.07);
  font-variant-numeric: tabular-nums;
}

.rule-row:nth-child(even) {
  background: rgba(15, 41, 74, 0.22);
}

.rule-head {
  border-top: none;
  background: rgba(15, 41, 74, 0.6);
  color: #7c93b3;
  font-size: 10px;
  letter-spacing: 0.4px;
}

.rule-antecedent {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
}

.rule-row em {
  font-style: normal;
  padding: 1px 7px;
  border-radius: 999px;
  border: 1px solid rgba(56, 189, 248, 0.22);
  background: rgba(56, 189, 248, 0.08);
  color: #bae6fd;
  font-size: 10px;
  white-space: nowrap;
}

.rule-row em.consequent {
  border-color: rgba(52, 211, 153, 0.28);
  background: rgba(52, 211, 153, 0.1);
  color: #6ee7b7;
}

.lift-value {
  color: #fbbf24;
  font-weight: 600;
}

.rule-note {
  margin: 8px 0 0;
  font-size: 10px;
  color: #64748b;
}

/* 方法卡 */
.method-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}

.method-card {
  padding: 13px 15px 12px;
  border-radius: 12px;
  border: 1px solid rgba(56, 189, 248, 0.14);
  background: linear-gradient(165deg, rgba(11, 30, 55, 0.92), rgba(7, 20, 38, 0.88));
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03), 0 10px 30px rgba(2, 10, 24, 0.28);
}

.method-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 7px;
  border-bottom: 1px dashed rgba(56, 189, 248, 0.16);
}

.method-top h3 {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  color: #dbeafe;
  letter-spacing: 0.4px;
}

.method-lib {
  font-size: 10px;
  color: #7dd3fc;
  border: 1px solid rgba(56, 189, 248, 0.22);
  border-radius: 999px;
  padding: 1px 8px;
  white-space: nowrap;
}

.method-goal {
  margin: 8px 0;
  font-size: 11px;
  line-height: 1.65;
  color: #94a3b8;
}

.method-block {
  display: flex;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 11px;
  line-height: 1.6;
}

.method-label {
  flex: 0 0 52px;
  color: #64748b;
  font-size: 10px;
  padding-top: 1px;
}

.method-block p {
  margin: 0;
  color: #cbd5e1;
}

.api-list {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.api-list code {
  padding: 1px 6px;
  border-radius: 4px;
  background: rgba(56, 189, 248, 0.09);
  border: 1px solid rgba(56, 189, 248, 0.16);
  color: #93c5fd;
  font-size: 10px;
  font-family: Consolas, 'Courier New', monospace;
}

.param-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.param-list span {
  color: #94a3b8;
  font-size: 10px;
}

.method-metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 8px 0;
}

.method-metrics span {
  padding: 2px 8px;
  border-radius: 6px;
  background: rgba(52, 211, 153, 0.08);
  border: 1px solid rgba(52, 211, 153, 0.18);
  color: #6ee7b7;
  font-size: 10px;
  font-variant-numeric: tabular-nums;
}

.method-conclusion {
  margin: 0;
  padding-top: 8px;
  border-top: 1px dashed rgba(56, 189, 248, 0.14);
  font-size: 11px;
  line-height: 1.7;
  color: #a5b4c8;
}

/* 代码片段 */
.snippet-panel {
  margin-bottom: 12px;
  padding-bottom: 12px;
}

.snippet-collapse {
  margin-top: 8px;
  border: none;
  --el-collapse-border-color: rgba(56, 189, 248, 0.12);
  --el-collapse-header-bg-color: transparent;
  --el-collapse-content-bg-color: transparent;
  --el-collapse-header-text-color: #bae6fd;
  --el-collapse-content-text-color: #cbd5e1;
}

.snippet-collapse :deep(.el-collapse-item__header) {
  background: rgba(15, 41, 74, 0.35);
  border-bottom: 1px solid rgba(56, 189, 248, 0.1);
  color: #bae6fd;
  font-size: 12px;
  padding-left: 10px;
  height: 38px;
  line-height: 38px;
}

.snippet-collapse :deep(.el-collapse-item__wrap) {
  background: transparent;
  border-bottom: 1px solid rgba(56, 189, 248, 0.1);
}

.snippet-collapse :deep(.el-collapse-item__content) {
  padding: 8px 10px 12px;
  color: #cbd5e1;
}

.code-block {
  margin: 0;
  max-height: 420px;
  overflow: auto;
  padding: 12px 14px;
  border-radius: 8px;
  border: 1px solid rgba(56, 189, 248, 0.14);
  background: rgba(4, 14, 28, 0.86);
  color: #a5f3fc;
  font-family: Consolas, 'Courier New', monospace;
  font-size: 11px;
  line-height: 1.7;
  white-space: pre;
}

.code-block code {
  font-family: inherit;
}

/* 口径说明 */
.note-panel {
  padding-bottom: 14px;
}

.note-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-top: 10px;
}

.note-grid h4 {
  margin: 0 0 6px;
  font-size: 12px;
  color: #dbeafe;
  font-weight: 600;
}

.note-list {
  margin: 0;
  padding-left: 14px;
  color: #94a3b8;
  font-size: 11px;
  line-height: 1.75;
}

.note-list strong {
  color: #7dd3fc;
  font-weight: 600;
}

.inline-code {
  padding: 1px 5px;
  border-radius: 4px;
  background: rgba(56, 189, 248, 0.09);
  color: #93c5fd;
  font-family: Consolas, 'Courier New', monospace;
  font-size: 10px;
}

.source-line {
  margin-top: 12px;
  padding-top: 9px;
  border-top: 1px dashed rgba(56, 189, 248, 0.18);
  color: #64748b;
  font-size: 10px;
}

@media (max-width: 1500px) {
  .kpi-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .note-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 1200px) {
  .grid-half,
  .grid-main {
    grid-template-columns: minmax(0, 1fr);
  }

  .method-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 900px) {
  .kpi-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .mining-screen {
    padding: 14px;
  }

  .screen-head h1 {
    font-size: 18px;
  }

  .pipeline {
    flex-wrap: wrap;
  }

  .rule-row {
    grid-template-columns: minmax(0, 1.8fr) minmax(0, 1.2fr) 0.7fr 0.7fr 0.7fr;
    font-size: 10px;
    padding: 7px 8px;
  }
}

@media (max-width: 640px) {
  .kpi-grid,
  .note-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .head-tools {
    width: 100%;
  }
}
</style>
