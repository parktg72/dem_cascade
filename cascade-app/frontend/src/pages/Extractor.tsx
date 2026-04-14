import React, { useEffect, useState } from 'react';
import { extractApi } from '../api/client';

interface ProgressState {
  running: boolean;
  done: number;
  total: number;
  current: string;
}

export default function Extractor() {
  const [progress, setProgress] = useState<ProgressState>({
    running: false, done: 0, total: 0, current: '',
  });

  useEffect(() => {
    const es = new EventSource('http://localhost:8765/api/extract/status/stream');
    es.onmessage = e => setProgress(JSON.parse(e.data) as ProgressState);
    es.onerror = () => es.close();
    return () => es.close();
  }, []);

  const startCheckup = async () => {
    await extractApi.startCheckup(2002, 2023);
  };

  const startFull = async () => {
    await extractApi.startFull();
  };

  const pct = progress.total ? Math.round((progress.done / progress.total) * 100) : 0;

  return (
    <div style={{ padding: '2rem' }}>
      <h2>Extractor</h2>
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '2rem' }}>
        <button onClick={startCheckup} style={btn}>Extract Health Checkup (2002–2023)</button>
        <button onClick={startFull} style={btn}>Extract Death + LTC Tables</button>
      </div>
      <div style={{ background: '#f8f9fa', padding: '1.5rem', borderRadius: '8px' }}>
        <p><b>Status:</b> {progress.running ? 'Running' : 'Idle'}</p>
        <p><b>Current:</b> {progress.current}</p>
        <p><b>Progress:</b> {progress.done} / {progress.total} ({pct}%)</p>
        <div style={{ background: '#dee2e6', borderRadius: '4px', height: '12px', marginTop: '8px' }}>
          <div style={{
            background: '#003087',
            width: `${pct}%`,
            height: '12px',
            borderRadius: '4px',
            transition: 'width 0.3s',
          }} />
        </div>
      </div>
    </div>
  );
}

const btn: React.CSSProperties = {
  padding: '10px 20px', background: '#003087', color: 'white',
  border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '14px',
};
