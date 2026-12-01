import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store/user'

const service = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

service.interceptors.request.use((config) => {
  const userStore = useUserStore()
  if (userStore.token) {
    config.headers.Authorization = `Bearer ${userStore.token}`
  }
  return config
})

function goLogin() {
  if (!window.location.pathname.startsWith('/login')) {
    const redirect = encodeURIComponent(window.location.pathname + window.location.search)
    window.location.assign(`/login?redirect=${redirect}`)
  }
}

service.interceptors.response.use(
  (response) => {
    // 文件下载：直接返回 Blob，不按 { code, message, data } 解析
    if (response.config?.responseType === 'blob') {
      return response.data
    }
    const body = response.data
    if (body && body.code === 0) {
      return body.data
    }
    const message = body?.message || '请求失败'
    ElMessage.error(message)
    return Promise.reject(new Error(message))
  },
  (error) => {
    const status = error.response?.status
    const body = error.response?.data
    const message =
      body?.message || (status ? `请求失败（${status}）` : '网络异常，请确认后端服务已启动')

    if (status === 401) {
      const userStore = useUserStore()
      userStore.clear()
      ElMessage.warning(body?.message || '登录已失效，请重新登录')
      goLogin()
    } else if (status === 403) {
      ElMessage.error(message)
    } else {
      ElMessage.error(message)
    }
    return Promise.reject(error)
  }
)

export default service
