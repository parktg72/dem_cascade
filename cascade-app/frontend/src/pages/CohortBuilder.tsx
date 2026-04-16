import { useState } from 'react';
import { extractApi, getErrorMessage } from '../api/client';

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
  ['age_min', 'Min Age (최소 연령)', 'number'],
  ['age_max', 'Max Age (최대 연령)', 'number'],
  ['start_yyyymm', 'Start YYYYMM (시작)', 'text'],
  ['end_yyyymm', 'End YYYYMM (종료)', 'text'],
];

const YYYYMM_RE = /^\d{4}(0[1-9]|1[0-2])$/;

function validate(form: FormState): string | null {
  const ageMin = Number(form.age_min);
  const ageMax = Number(form.age_max);
  if (isNaN(ageMin) || isNaN(ageMax) || ageMin < 0 || ageMax > 120) {
    return '연령은 0~120 범위여야 합니다.';
  }
  if (ageMin > ageMax) {
    return `최소 연령(${ageMin})이 최대 연령(${ageMax})보다 클 수 없습니다.`;
  }
  if (!YYYYMM_RE.test(form.start_yyyymm)) {
    return `시작일 형식이 올바르지 않습니다: "${form.start_yyyymm}" (YYYYMM, 예: 200901)`;
  }
  if (!YYYYMM_RE.test(form.end_yyyymm)) {
    return `종료일 형식이 올바르지 않습니다: "${form.end_yyyymm}" (YYYYMM, 예: 202312)`;
  }
  if (form.start_yyyymm > form.end_yyyymm) {
    return `시작일(${form.start_yyyymm})이 종료일(${form.end_yyyymm})보다 늦을 수 없습니다.`;
  }
  const codes = form.icd_codes.split(',').map(s => s.trim()).filter(Boolean);
  if (codes.length === 0) {
    return 'ICD 코드를 하나 이상 입력하세요.';
  }
  const icdRe = /^[A-Z]\d{2,5}$/;
  for (const code of codes) {
    if (!icdRe.test(code)) {
      return `유효하지 않은 ICD 코드: "${code}" (예: F00, G300)`;
    }
  }
  return null;
}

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
  const [validationError, setValidationError] = useState('');
  const [running, setRunning] = useState(false);

  const updateField = (key: keyof FormState, value: string) => {
    setForm(p => ({ ...p, [key]: value }));
    setValidationError('');
  };

  const start = async () => {
    const err = validate(form);
    if (err) {
      setValidationError(err);
      return;
    }
    setRunning(true);
    setStatus('추출 시작 중...');
    setValidationError('');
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
        ? `✅ 추출을 시작했습니다. ${data.months}개월 대기열에 등록됨.`
        : '❌ ' + (data.error ?? '요청 실패'));
    } catch (e: unknown) {
      setStatus('❌ ' + getErrorMessage(e));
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
              onChange={e => updateField(key, e.target.value)}
              style={{ width: '100%', padding: '8px', border: '1px solid #ccc', borderRadius: '4px', boxSizing: 'border-box' }}
            />
          </div>
        ))}
      </div>
      <div style={{ marginTop: '1rem' }}>
        <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>ICD Codes (쉼표 구분)</label>
        <textarea
          value={form.icd_codes}
          onChange={e => updateField('icd_codes', e.target.value)}
          rows={3}
          style={{ width: '100%', padding: '8px', border: '1px solid #ccc', borderRadius: '4px', boxSizing: 'border-box' }}
        />
      </div>
      {validationError && (
        <p style={{ color: '#c00', marginTop: '0.5rem', fontSize: '14px', fontWeight: 500 }}>
          ⚠ {validationError}
        </p>
      )}
      <button
        onClick={start}
        disabled={running}
        style={{ marginTop: '1rem', padding: '10px 24px', background: '#003087', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '14px', opacity: running ? 0.6 : 1 }}
      >
        {running ? '시작 중...' : 'Start Extraction'}
      </button>
      {status && (
        <p style={{ marginTop: '1rem', padding: '0.75rem', background: '#f8f9fa', borderRadius: '4px' }}>
          {status}
        </p>
      )}
    </div>
  );
}
