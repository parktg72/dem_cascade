import React, { useEffect, useState } from 'react';
import { extractApi, analysisApi } from '../api/client';

interface ExtractStatus {
  running: boolean;
  done: number;
  total: number;
  current: string;
}

interface AnalysisStatus {
  status: string;
  cascade?: unknown[];
}

export default function Dashboard() {
  const [extractStatus, setExtractStatus] = useState<ExtractStatus | null>(null);
  const [analysisStatus, setAnalysisStatus] = useState<AnalysisStatus | null>(null);

  useEffect(() => {
    const poll = setInterval(async () => {
      try {
        const [ex, an] = await Promise.all([
          extractApi.getStatus(),
          analysisApi.getResults(),
        ]);
        setExtractStatus(ex.data as ExtractStatus);
        setAnalysisStatus(an.data as AnalysisStatus);
      } catch {
        // backend may not be running yet
      }
    }, 2000);
    return () => clearInterval(poll);
  }, []);

  return (
    <div style={{ padding: '2rem' }}>
      <h1 style={{ color: '#003087', marginBottom: '1.5rem' }}>
        Dementia Cascade of Care
      </h1>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
        <div style={cardStyle}>
          <h3>Extraction Status</h3>
          {extractStatus ? (
            <>
              <p>Status: <b>{extractStatus.running ? 'Running' : 'Idle'}</b></p>
              <p>Progress: {extractStatus.done} / {extractStatus.total}</p>
              <p>Current: {extractStatus.current}</p>
            </>
          ) : <p>Not started</p>}
        </div>
        <div style={cardStyle}>
          <h3>Analysis Status</h3>
          {analysisStatus ? (
            <>
              <p>Status: <b>{analysisStatus.status}</b></p>
              <p>Stages computed: {analysisStatus.cascade?.length ?? 0}</p>
            </>
          ) : <p>Not started</p>}
        </div>
      </div>
    </div>
  );
}

const cardStyle: React.CSSProperties = {
  background: '#f8f9fa', borderRadius: '8px',
  padding: '1.5rem', border: '1px solid #dee2e6',
};
