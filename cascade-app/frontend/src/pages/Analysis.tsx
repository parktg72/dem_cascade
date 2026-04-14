import React, { useState } from 'react';
import { analysisApi } from '../api/client';
import type { CascadeResult } from '../api/client';

interface AnalysisResults {
  status: string;
  cascade?: CascadeResult[];
}

export default function Analysis() {
  const [params, setParams] = useState({ year: 2022, kdsq_cutoff: 6 });
  const [results, setResults] = useState<AnalysisResults | null>(null);
  const [running, setRunning] = useState(false);

  const run = async () => {
    setRunning(true);
    await analysisApi.run(params);
    const poll = setInterval(async () => {
      const res = await analysisApi.getResults();
      const data = res.data as AnalysisResults;
      setResults(data);
      if (data.status !== 'running') {
        clearInterval(poll);
        setRunning(false);
      }
    }, 1000);
  };

  return (
    <div style={{ padding: '2rem' }}>
      <h2>Analysis</h2>
      <div style={{ display: 'flex', gap: '1.5rem', marginBottom: '1.5rem', alignItems: 'flex-end' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>Year</label>
          <input
            type="number"
            value={params.year}
            onChange={e => setParams(p => ({ ...p, year: Number(e.target.value) }))}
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
          style={{ padding: '10px 24px', background: '#003087', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
        >
          {running ? 'Running...' : 'Run Analysis'}
        </button>
      </div>
      {results && (
        <div>
          <p><b>Status:</b> {results.status}</p>
          {results.cascade && results.cascade.length > 0 && (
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
                    <td style={{ padding: '8px 12px' }}>{r.pct_ci_lo.toFixed(1)}–{r.pct_ci_hi.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
