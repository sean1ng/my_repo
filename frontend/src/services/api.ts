/**
 * Axios HTTP client — pre-configured with JWT auth interceptor.
 */
import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// ── Request interceptor: attach JWT ──
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('access_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Response interceptor: handle 401 ──
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default api;

// ── Typed API helpers ──

export interface LoginPayload {
  username: string;
  password: string;
}

export interface RegisterPayload {
  username: string;
  email: string;
  password: string;
  organization?: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserInfo;
}

export interface UserInfo {
  id: string;
  username: string;
  email: string;
  role: string;
  organization?: string;
}

export interface StandardItem {
  id: string;
  code: string;
  title: string;
  category: string;
  version: string;
  status: string;
  chunk_count: number;
  created_at: string;
}

export interface Citation {
  standard_code: string;
  standard_title: string;
  clause_number?: string;
  section_title?: string;
  content: string;
  is_mandatory: boolean;
  relevance_score: number;
}

export interface SpecSearchResult {
  query: string;
  answer: string;
  citations: Citation[];
  processing_time_ms: number;
}

export interface ConversationItem {
  id: string;
  title?: string;
  context_type: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

// ── Auth API ──
export const authAPI = {
  login: (data: LoginPayload) =>
    api.post<TokenResponse>('/auth/login', data),
  register: (data: RegisterPayload) =>
    api.post<UserInfo>('/auth/register', data),
  me: () => api.get<UserInfo>('/auth/me'),
};

// ── Standards API ──
export const standardsAPI = {
  list: (params?: { category?: string }) =>
    api.get<StandardItem[]>('/specs/', { params }),
  get: (id: string) =>
    api.get<StandardItem>(`/specs/${id}`),
  search: (query: string, topK?: number, standardCodes?: string[]) =>
    api.post<SpecSearchResult>('/specs/search', {
      query,
      top_k: topK || 8,
      standard_codes: standardCodes,
    }),
  upload: (file: File, standardCode: string) => {
    const form = new FormData();
    form.append('file', file);
    return api.post(`/specs/upload?standard_code=${standardCode}`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

// ── AI API ──
export const aiAPI = {
  listConversations: () =>
    api.get<ConversationItem[]>('/ai/conversations'),
  getConversation: (id: string) =>
    api.get(`/ai/conversations/${id}`),
  chat: (data: {
    conversation_id?: string;
    project_id?: string;
    message: string;
    context_type?: string;
    stream?: boolean;
  }) => api.post('/ai/chat', data),
};

// ── Design API ──
export const designAPI = {
  stormwater: (params: object) =>
    api.post('/design/stormwater', params),
  sewerCapacity: (params: object) =>
    api.post('/design/sewer-capacity', params),
};

// ── Drawing API ──
export const drawingAPI = {
  planView: (params: object) =>
    api.post('/drawing/plan-view', params, { responseType: 'blob' }),
  profileView: (params: object) =>
    api.post('/drawing/profile-view', params, { responseType: 'blob' }),
};
