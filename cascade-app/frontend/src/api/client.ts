import axios from 'axios';

const BASE = 'http://localhost:8765';
const api = axios.create({ baseURL: BASE });

export interface ConnectRequest {
  host: string;
  port: number;
  user: string;
  password: string;
}

export interface CohortRequest {
  age_min: number;
  age_max: number;
  sex: string | null;
  icd_codes: string[];
  icd_match: string;
  icd_positions: number[];
  start_yyyymm: string;
  end_yyyymm: string;
  salt: string;
}

export interface CascadeResult {
  stage: number;
  label: string;
  n: number;
  pct_prev: number;
  pct_ci_lo: number;
  pct_ci_hi: number;
  year: number;
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (error.response?.status === 422) {
      const detail = error.response.data?.detail;
      if (Array.isArray(detail) && detail.length > 0) {
        return detail.map((d: { msg: string }) => d.msg).join(', ');
      }
      if (typeof detail === 'string') return detail;
      return '입력값이 올바르지 않습니다.';
    }
    if (error.code === 'ERR_NETWORK') {
      return '서버에 연결할 수 없습니다. 백엔드가 실행 중인지 확인하세요.';
    }
    if (error.response?.data?.detail) {
      return String(error.response.data.detail);
    }
    return '요청 처리 중 오류가 발생했습니다.';
  }
  return error instanceof Error ? error.message : '알 수 없는 오류가 발생했습니다.';
}

export const dbApi = {
  connect: (req: ConnectRequest) => api.post('/api/db/connect', req),
  test: () => api.get('/api/db/test'),
  disconnect: () => api.post('/api/db/disconnect'),
};

export const extractApi = {
  startCohort: (req: CohortRequest) => api.post('/api/extract/cohort', req),
  startCheckup: (start: number, end: number) =>
    api.post(`/api/extract/checkup?start_year=${start}&end_year=${end}`),
  startFull: () => api.post('/api/extract/full'),
  getStatus: () => api.get('/api/extract/status'),
};

export const analysisApi = {
  run: (params: { year: number; kdsq_cutoff: number }) =>
    api.post('/api/analysis/run', params),
  getResults: () => api.get('/api/analysis/results'),
};

export const reportApi = {
  build: (params: { journal: string; year: number; cascade_results: CascadeResult[] }) =>
    api.post('/api/report/build', params),
  getStatus: () => api.get('/api/report/status'),
};
