import { useEffect, useState } from 'react';
import { extractApi, analysisApi, getErrorMessage } from '../api/client';
import type { CSSProperties } from 'react';

interface ExtractStatus {
  running: boolean;
  done: number;
  total: number;
  current: string;
  error?: string;
}

interface AnalysisStatus {
  status: string;
  cascade?: unknown[];
  error_message?: string;
}

export default function Dashboard() {
  const [extractStatus, setExtractStatus] = useState<ExtractStatus | null>(null);
  const [analysisStatus, setAnalysisStatus] = useState<AnalysisStatus | null>(null);
  const [connectionError, setConnectionError] = useState('');

  useEffect(() => {
    const poll = setInterval(async () => {
      try {
        const [ex, an] = await Promise.all([
          extractApi.getStatus(),
          analysisApi.getResults(),
        ]);
        setExtractStatus(ex.data as ExtractStatus);
        setAnalysisStatus(an.data as AnalysisStatus);
        setConnectionError('');
      } catch (e: unknown) {
        setConnectionError(getErrorMessage(e));
      }
    }, 2000);
    return () => clearInterval(poll);
  }, []);

  return (
    <div style={{ padding: '2rem' }}>
      <h1 style={{ color: '#003087', marginBottom: '1.5rem' }}>
        Dementia Cascade of Care
      </h1>
      {connectionError && (
        <div style={errorBanner}>{connectionError}</div>
      )}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
        <div style={cardStyle}>
          <h3>Extraction Status</h3>
          {extractStatus ? (
            <>
              <p>Status: <b>{extractStatus.running ? '실행 중' : '대기'}</b></p>
              <p>Progress: {extractStatus.done} / {extractStatus.total}</p>
              <p>Current: {extractStatus.current}</p>
              {extractStatus.error && (
                <p style={errorText}>{extractStatus.error}</p>
              )}
            </>
          ) : <p>{connectionError ? '서버 연결 대기 중...' : '아직 시작되지 않음'}</p>}
        </div>
        <div style={cardStyle}>
          <h3>Analysis Status</h3>
          {analysisStatus ? (
            <>
              <p>Status: <b>{statusLabel(analysisStatus.status)}</b></p>
              <p>Stages computed: {analysisStatus.cascade?.length ?? 0}</p>
              {analysisStatus.error_message && (
                <p style={errorText}>{analysisStatus.error_message}</p>
              )}
            </>
          ) : <p>{connectionError ? '서버 연결 대기 중...' : '아직 시작되지 않음'}</p>}
        </div>
      </div>
    </div>
  );
}

function statusLabel(status: string): string {
  switch (status) {
    case 'idle': return '대기';
    case 'running': return '실행 중';
    case 'done': return '완료';
    case 'error': return '오류';
    default: return status;
  }
}

const cardStyle: CSSProperties = {
  background: '#f8f9fa', borderRadius: '8px',
  padding: '1.5rem', border: '1px solid #dee2e6',
};

const errorBanner: CSSProperties = {
  background: '#fff3f3', border: '1px solid #e0b0b0', borderRadius: '6px',
  padding: '0.75rem 1rem', marginBottom: '1.5rem', color: '#8b0000',
};

const errorText: CSSProperties = {
  color: '#c00', marginTop: '0.5rem', fontWeight: 500,
};
