import React, { useState } from 'react';
import { reportApi } from '../api/client';

export default function ReportBuilder() {
  const [journal, setJournal] = useState('jama');
  const [year, setYear] = useState(2022);
  const [status, setStatus] = useState('');

  const build = async () => {
    setStatus('Building report...');
    try {
      await reportApi.build({ journal, year, cascade_results: [] });
      const poll = setInterval(async () => {
        const s = await reportApi.getStatus();
        const data = s.data as { output_dir?: string };
        if (data.output_dir) {
          setStatus(`✅ Report saved to: ${data.output_dir}`);
          clearInterval(poll);
        }
      }, 1000);
    } catch (e: unknown) {
      setStatus('❌ Error: ' + (e instanceof Error ? e.message : String(e)));
    }
  };

  return (
    <div style={{ padding: '2rem', maxWidth: '500px' }}>
      <h2>Report Builder</h2>
      <div style={{ marginBottom: '1rem' }}>
        <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>Journal Style</label>
        <select
          value={journal}
          onChange={e => setJournal(e.target.value)}
          style={{ padding: '8px', border: '1px solid #ccc', borderRadius: '4px', width: '100%' }}
        >
          <option value="jama">JAMA</option>
          <option value="lancet">Lancet</option>
          <option value="bmj">BMJ</option>
          <option value="grayscale">Grayscale</option>
        </select>
      </div>
      <div style={{ marginBottom: '1rem' }}>
        <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>Index Year</label>
        <input
          type="number"
          value={year}
          onChange={e => setYear(Number(e.target.value))}
          style={{ padding: '8px', border: '1px solid #ccc', borderRadius: '4px', width: '100%', boxSizing: 'border-box' }}
        />
      </div>
      <button
        onClick={build}
        style={{ padding: '10px 24px', background: '#003087', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
      >
        Build Report Package
      </button>
      {status && (
        <p style={{ marginTop: '1rem', padding: '0.75rem', background: '#f8f9fa', borderRadius: '4px' }}>
          {status}
        </p>
      )}
    </div>
  );
}
