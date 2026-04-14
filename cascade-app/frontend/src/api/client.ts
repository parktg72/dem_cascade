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
