import { useState } from 'react';
import { dbApi, getErrorMessage } from '../api/client';
import type { CSSProperties } from 'react';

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
  const [connecting, setConnecting] = useState(false);

  const canSubmit = form.host.trim() !== '' && form.user.trim() !== ''
    && form.port >= 1 && form.port <= 65535;

  const connect = async () => {
    if (!canSubmit) return;
    setConnecting(true);
    setStatus('연결 중...');
    try {
      const res = await dbApi.connect({ ...form, port: Number(form.port) });
      const data = res.data as { success: boolean; message: string };
      setStatus(data.success ? '✅ ' + data.message : '❌ ' + data.message);
    } catch (e: unknown) {
      setStatus('❌ ' + getErrorMessage(e));
    }
    setConnecting(false);
  };

  const test = async () => {
    setTesting(true);
    try {
      const res = await dbApi.test();
      const data = res.data as { connected: boolean; error?: string };
      setStatus(data.connected ? '✅ 연결 정상' : '❌ ' + (data.error ?? '연결 실패'));
    } catch (e: unknown) {
      setStatus('❌ ' + getErrorMessage(e));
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
            {fieldLabel(field)}
          </label>
          <input
            type={field === 'password' ? 'password' : field === 'port' ? 'number' : 'text'}
            value={form[field]}
            onChange={e => setForm(p => ({ ...p, [field]: e.target.value }))}
            placeholder={fieldPlaceholder(field)}
            style={inputStyle}
          />
        </div>
      ))}
      {!canSubmit && form.host !== '' && (
        <p style={{ color: '#c00', fontSize: '13px', marginBottom: '0.5rem' }}>
          호스트, 사용자, 포트(1~65535)를 올바르게 입력하세요.
        </p>
      )}
      <div style={{ display: 'flex', gap: '1rem' }}>
        <button onClick={connect} disabled={!canSubmit || connecting} style={btnStyle('#003087')}>
          {connecting ? '연결 중...' : 'Connect'}
        </button>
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

function fieldLabel(field: string): string {
  const labels: Record<string, string> = {
    host: 'Host (호스트)', port: 'Port (포트)',
    user: 'User (사용자)', password: 'Password (비밀번호)',
  };
  return labels[field] ?? field;
}

function fieldPlaceholder(field: string): string {
  const ph: Record<string, string> = {
    host: '예: 10.0.0.1', port: '30015',
    user: '예: NHIS_USER', password: '',
  };
  return ph[field] ?? '';
}

const inputStyle: CSSProperties = {
  width: '100%', padding: '8px', border: '1px solid #ccc',
  borderRadius: '4px', fontSize: '14px', boxSizing: 'border-box',
};

const btnStyle = (bg: string): CSSProperties => ({
  padding: '8px 20px', background: bg, color: 'white',
  border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '14px',
});
