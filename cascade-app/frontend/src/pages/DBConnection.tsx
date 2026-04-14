import React, { useState } from 'react';
import { dbApi } from '../api/client';

interface FormState {
  host: string;
  port: number;
  user: string;
  password: string;
}

export default function DBConnection() {
  const [form, setForm] = useState<FormState>({ host: '', port: 30015, user: '', password: '' });
  const [status, setStatus] = useState('');
  const [testing, setTesting] = useState(false);

  const connect = async () => {
    setStatus('Connecting...');
    try {
      const res = await dbApi.connect({ ...form, port: Number(form.port) });
      const data = res.data as { success: boolean; message: string };
      setStatus(data.success ? '✅ ' + data.message : '❌ ' + data.message);
    } catch (e: unknown) {
      setStatus('❌ Error: ' + (e instanceof Error ? e.message : String(e)));
    }
  };

  const test = async () => {
    setTesting(true);
    try {
      const res = await dbApi.test();
      const data = res.data as { connected: boolean; error?: string };
      setStatus(data.connected ? '✅ Connection OK' : '❌ ' + data.error);
    } catch {
      setStatus('❌ Connection failed');
    }
    setTesting(false);
  };

  type FieldKey = keyof FormState;

  return (
    <div style={{ padding: '2rem', maxWidth: '480px' }}>
      <h2>DB Connection</h2>
      {(['host', 'port', 'user', 'password'] as FieldKey[]).map(field => (
        <div key={field} style={{ marginBottom: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>
            {field.charAt(0).toUpperCase() + field.slice(1)}
          </label>
          <input
            type={field === 'password' ? 'password' : field === 'port' ? 'number' : 'text'}
            value={form[field]}
            onChange={e => setForm(p => ({ ...p, [field]: e.target.value }))}
            style={inputStyle}
          />
        </div>
      ))}
      <div style={{ display: 'flex', gap: '1rem' }}>
        <button onClick={connect} style={btnStyle('#003087')}>Connect</button>
        <button onClick={test} disabled={testing} style={btnStyle('#555')}>
          {testing ? 'Testing...' : 'Test'}
        </button>
      </div>
      {status && (
        <p style={{ marginTop: '1rem', padding: '0.75rem', background: '#f8f9fa', borderRadius: '4px' }}>
          {status}
        </p>
      )}
    </div>
  );
}

const inputStyle: React.CSSProperties = {
  width: '100%', padding: '8px', border: '1px solid #ccc',
  borderRadius: '4px', fontSize: '14px', boxSizing: 'border-box',
};

const btnStyle = (bg: string): React.CSSProperties => ({
  padding: '8px 20px', background: bg, color: 'white',
  border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '14px',
});
