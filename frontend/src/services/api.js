import axios from 'axios'

const API_BASE_URL = '/api'

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Query Analysis API
export const analyzeQuery = async (query, queryType, jurisdiction, topK) => {
  const response = await api.post('/analyze', {
    query,
    query_type: queryType,
    jurisdiction,
    top_k: topK,
  })
  return response.data
}

// Chat API
export const sendChatMessage = async (messages, context) => {
  const response = await api.post('/chat', {
    messages,
    context,
  })
  return response.data
}

// Get Quick Questions
export const getQuickQuestions = async () => {
  const response = await api.get('/chat/quick-questions')
  return response.data
}

// Cases API
export const getCases = async (search, court, year, jurisdiction, limit) => {
  const params = new URLSearchParams()
  if (search) params.append('search', search)
  if (court) params.append('court', court)
  if (year) params.append('year', year)
  if (jurisdiction) params.append('jurisdiction', jurisdiction)
  if (limit) params.append('limit', limit)
  
  const response = await api.get(`/cases?${params.toString()}`)
  return response.data
}

export const getCase = async (caseId) => {
  const response = await api.get(`/cases/${caseId}`)
  return response.data
}

export const createCase = async (caseData) => {
  const response = await api.post('/cases', caseData)
  return response.data
}

// Graph API
export const getGraph = async () => {
  const response = await api.get('/graph')
  return response.data
}

// Stats API
export const getStats = async () => {
  const response = await api.get('/stats')
  return response.data
}

// Health Check
export const healthCheck = async () => {
  const response = await api.get('/health')
  return response.data
}

// Query Types
export const getQueryTypes = async () => {
  const response = await api.get('/query-types')
  return response.data
}

// Jurisdictions
export const getJurisdictions = async () => {
  const response = await api.get('/jurisdictions')
  return response.data
}

export default api
