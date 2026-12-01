import request from './request'

export function getStatsDashboard(params) {
  return request.get('/stats/dashboard', { params })
}

export function getEnterpriseStats(params) {
  return request.get('/stats/enterprise', { params })
}

export function getStatsOverview() {
  return request.get('/stats/overview')
}
