import React, { useState } from 'react';
import { extractApi } from '../api/client';

const DEFAULT_ICD = ['F00', 'F000', 'F001', 'F002', 'F009', 'F01', 'F03', 'G300', 'G309'];

interface FormState {
  age_min: number;
  age_max: number;
  start_yyyymm: string;
  end_yyyymm: string;
  icd_codes: string;
  salt: string;
}

const FIELDS: Array<[keyof FormState, string, string]> = [
  ['age_min', 'Min Age', 'number'],
  ['age_max', 'Max Age', 'number'],
  ['start_yyyymm', 'Start YYYYMM', 'text'],
  ['end_yyyymm', 'End YYYYMM', 'text'],
];

export default function CohortBuilder() {
  const [form, setForm] = useState<FormState>({
    age_min: 65,
    age_max: 99,
    start_yyyymm: '200901',
    end_yyyymm: '202312',
    icd_codes: DEFAULT_ICD.join(', '),
    salt: 'cascade_salt_2024',
  });
  const [status, setStatus] = useState('');
  const [running, setRunning] = useState(false);

  const start = async () => {
    setRunning(true);
    setStatus('Starting extraction...');
    try {
      const req = {
        age_min: Number(form.age_min),
        age_max: Number(form.age_max),
        sex: null,
        icd_codes: form.icd_codes.split(',').map(s => s.trim()).filter(Boolean),
        icd_match: 'any',
        icd_positions: [1, 2],
        start_yyyymm: form.start_yyyymm,
        end_yyyymm: form.end_yyyymm,
        salt: form.salt,
      };
      const res = await extractApi.startCohort(req);
      const data = res.data as { success: boolean; months?: number; error?: string };
      setStatus(data.success
        ? `✅ Extraction started. ${data.months} months queued.`
        : '❌ ' + data.error);
    } catch (e: unknown) {
      setStatus('❌ Error: ' + (e instanceof Error ? e.message : String(e)));
    }
    setRunning(false);
  };

  return (
    <div style={{ padding: '2rem', maxWidth: '600px' }}>
      <h2>Cohort Builder</h2>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
        {FIELDS.map(([key, label, type]) => (
          <div key={key}>
            <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>{label}</label>
            <input
              type={type}
              value={form[key]}
              onChange={e => setForm(p => ({ ...p, [key]: e.target.value }))}
              style={{ width: '100%', padding: '8px', border: '1px solid #ccc', borderRadius: '4px', boxSizing: 'border-box' }}
            />
          </div>
        ))}
      </div>
      <div style={{ marginTop: '1rem' }}>
        <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>ICD Codes (comma-separated)</label>
        <textarea
          value={form.icd_codes}
          onChange={e => setForm(p => ({ ...p, icd_codes: e.target.value }))}
          rows={3}
          style={{ width: '100%', padding: '8px', border: '1px solid #ccc', borderRadius: '4px', boxSizing: 'border-box' }}
        />
      </div>
      <button
        onClick={start}
        disabled={running}
        style={{ marginTop: '1rem', padding: '10px 24px', background: '#003087', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '14px' }}
      >
        {running ? 'Starting...' : 'Start Extraction'}
      </button>
      {status && (
        <p style={{ marginTop: '1rem', padding: '0.75rem', background: '#f8f9fa', borderRadius: '4px' }}>
          {status}
        </p>
      )}
    </div>
  );
}
