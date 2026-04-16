import { useState, useRef, useEffect } from 'react';
import { analysisApi, getErrorMessage } from '../api/client';
import type { CascadeResult } from '../api/client';

interface AnalysisResults {
  status: string;
  cascade?: CascadeResult[];
  error_message?: string;
}

export default function Analysis() {
  const [params, setParams] = useState({ year: 2022, kdsq_cutoff: 6 });
  const [results, setResults] = useState<AnalysisResults | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, []);

  const run = async () => {
    setRunning(true);
    setError('');
    setResults(null);
    try {
      await analysisApi.run(params);
    } catch (e: unknown) {
      setError(getErrorMessage(e));
      setRunning(false);
      return;
    }

    pollRef.current = setInterval(async () => {
      try {
        const res = await analysisApi.getResults();
        const data = res.data as AnalysisResults;
        setResults(data);
        if (data.status !== 'running') {
          if (pollRef.current) clearInterval(pollRef.current);
          setRunning(false);
          if (data.status === 'error' && data.error_message) {
            setError(data.error_message);
          }
        }
      } catch (e: unknown) {
        if (pollRef.current) clearInterval(pollRef.current);
        setError(getErrorMessage(e));
        setRunning(false);
      }
    }, 1000);
  };

  return (
    <div style={{ padding: '2rem' }}>
      <h2>Analysis</h2>
      <div style={{ display: 'flex', gap: '1.5rem', marginBottom: '1.5rem', alignItems: 'flex-end' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>Year (연도)</label>
          <input
            type="number"
            value={params.year}
            onChange={e => setParams(p => ({ ...p, year: Number(e.target.value) }))}
            min={2002} max={2030}
            style={{ padding: '8px', border: '1px solid #ccc', borderRadius: '4px', width: '100px' }}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>KDSQ-C Cutoff</label>
          <select
            value={params.kdsq_cutoff}
            onChange={e => setParams(p => ({ ...p, kdsq_cutoff: Number(e.target.value) }))}
            style={{ padding: '8px', border: '1px solid #ccc', borderRadius: '4px' }}
          >
            <option value={4}>≥ 4</option>
            <option value={6}>≥ 6 (default)</option>
            <option value={8}>≥ 8</option>
          </select>
        </div>
        <button
          onClick={run}
          disabled={running}
          style={{ padding: '10px 24px', background: running ? '#999' : '#003087', color: 'white', border: 'none', borderRadius: '4px', cursor: running ? 'not-allowed' : 'pointer' }}
        >
          {running ? '분석 중...' : 'Run Analysis'}
        </button>
      </div>
      {error && (
        <div style={{ background: '#fff3f3', border: '1px solid #e0b0b0', borderRadius: '6px', padding: '0.75rem 1rem', marginBottom: '1rem', color: '#8b0000' }}>
          {error}
        </div>
      )}
      {results && results.status === 'done' && results.error_message && !error && (
        <div style={{ background: '#fff8e1', border: '1px solid #e0c060', borderRadius: '6px', padding: '0.75rem 1rem', marginBottom: '1rem', color: '#665500' }}>
          {results.error_message}
        </div>
      )}
      {results && results.cascade && results.cascade.length > 0 && (
        <div>
          <p><b>Status:</b> {statusLabel(results.status)}</p>
          <table style={{ borderCollapse: 'collapse', marginTop: '1rem', width: '100%' }}>
            <thead>
              <tr style={{ background: '#003087', color: 'white' }}>
                {['Stage', 'Label', 'N', '% of Prevalent', '95% CI'].map(h => (
                  <th key={h} style={{ padding: '8px 12px', textAlign: 'left' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {results.cascade.map((r: CascadeResult) => (
                <tr key={r.stage} style={{ borderBottom: '1px solid #dee2e6' }}>
                  <td style={{ padding: '8px 12px' }}>{r.stage}</td>
                  <td style={{ padding: '8px 12px' }}>{r.label}</td>
                  <td style={{ padding: '8px 12px' }}>{r.n.toLocaleString()}</td>
                  <td style={{ padding: '8px 12px' }}>{r.pct_prev.toFixed(1)}%</td>
                  <td style={{ padding: '8px 12px' }}>{r.pct_ci_lo.toFixed(1)}-{r.pct_ci_hi.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function statusLabel(status: string): string {
  switch (status) {
    case 'idle': return '대기';
    case 'running': return '분석 중';
    case 'done': return '완료';
    case 'error': return '오류';
    default: return status;
  }
}
