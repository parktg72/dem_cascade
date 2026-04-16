import { useEffect, useState, useRef } from 'react';
import { extractApi, getErrorMessage } from '../api/client';
import type { CSSProperties } from 'react';

interface ProgressState {
  running: boolean;
  done: number;
  total: number;
  current: string;
  error?: string;
}

export default function Extractor() {
  const [progress, setProgress] = useState<ProgressState>({
    running: false, done: 0, total: 0, current: '', error: '',
  });
  const [status, setStatus] = useState('');
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    const es = new EventSource('http://localhost:8765/api/extract/status/stream');
    esRef.current = es;
    es.onmessage = e => {
      const data = JSON.parse(e.data) as ProgressState;
      setProgress(data);
      if (data.error) {
        setStatus('❌ ' + data.error);
      }
    };
    es.onerror = () => {
      setStatus('서버 연결이 끊어졌습니다. 페이지를 새로고침하세요.');
      es.close();
    };
    return () => es.close();
  }, []);

  const startCheckup = async () => {
    setStatus('');
    try {
      const res = await extractApi.startCheckup(2002, 2023);
      const data = res.data as { success: boolean; error?: string };
      if (!data.success) setStatus('❌ ' + (data.error ?? '요청 실패'));
    } catch (e: unknown) {
      setStatus('❌ ' + getErrorMessage(e));
    }
  };

  const startFull = async () => {
    setStatus('');
    try {
      const res = await extractApi.startFull();
      const data = res.data as { success: boolean; error?: string };
      if (!data.success) setStatus('❌ ' + (data.error ?? '요청 실패'));
    } catch (e: unknown) {
      setStatus('❌ ' + getErrorMessage(e));
    }
  };

  const pct = progress.total ? Math.round((progress.done / progress.total) * 100) : 0;

  return (
    <div style={{ padding: '2rem' }}>
      <h2>Extractor</h2>
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '2rem' }}>
        <button onClick={startCheckup} disabled={progress.running} style={btn(progress.running)}>
          Extract Health Checkup (2002-2023)
        </button>
        <button onClick={startFull} disabled={progress.running} style={btn(progress.running)}>
          Extract Death + LTC Tables
        </button>
      </div>
      <div style={{ background: '#f8f9fa', padding: '1.5rem', borderRadius: '8px' }}>
        <p><b>Status:</b> {progress.running ? '실행 중' : '대기'}</p>
        <p><b>Current:</b> {progress.current || '-'}</p>
        <p><b>Progress:</b> {progress.done} / {progress.total} ({pct}%)</p>
        <div style={{ background: '#dee2e6', borderRadius: '4px', height: '12px', marginTop: '8px' }}>
          <div style={{
            background: progress.error ? '#c00' : '#003087',
            width: `${pct}%`,
            height: '12px',
            borderRadius: '4px',
            transition: 'width 0.3s',
          }} />
        </div>
      </div>
      {status && (
        <p style={{ marginTop: '1rem', padding: '0.75rem', background: status.startsWith('❌') ? '#fff3f3' : '#f8f9fa', borderRadius: '4px', color: status.startsWith('❌') ? '#8b0000' : 'inherit' }}>
          {status}
        </p>
      )}
    </div>
  );
}

const btn = (disabled: boolean): CSSProperties => ({
  padding: '10px 20px', background: disabled ? '#999' : '#003087', color: 'white',
  border: 'none', borderRadius: '4px', cursor: disabled ? 'not-allowed' : 'pointer', fontSize: '14px',
});
