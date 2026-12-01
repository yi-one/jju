import request from './request'

// V6 数据挖掘算法演示：结果全部来自离线训练 JSON，页面不触发训练
export function getAlgorithmAll() {
  return request.get('/algorithm/all')
}

export function getAlgorithmOverview() {
  return request.get('/algorithm/overview')
}

export function getAlgorithmFeatures() {
  return request.get('/algorithm/features')
}

export function getAlgorithmCluster() {
  return request.get('/algorithm/cluster')
}

export function getAlgorithmClassification() {
  return request.get('/algorithm/classification')
}

export function getAlgorithmAssociation() {
  return request.get('/algorithm/association')
}

export function getAlgorithmMethod() {
  return request.get('/algorithm/method')
}
