import { useState, useRef, useEffect } from 'react';
import { reportApi, getErrorMessage } from '../api/client';

const MAX_POLLS = 300;

export default function ReportBuilder() {
  const [journal, setJournal] = useState('jama');
  const [year, setYear] = useState(2022);
  const [status, setStatus] = useState('');
  const [building, setBuilding] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const pollCountRef = useRef(0);

  useEffect(() => {
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, []);

  const build = async () => {
    setBuilding(true);
    setStatus('보고서 생성 중...');
    pollCountRef.current = 0;
    try {
      await reportApi.build({ journal, year, cascade_results: [] });

      pollRef.current = setInterval(async () => {
        pollCountRef.current += 1;
        if (pollCountRef.current > MAX_POLLS) {
          if (pollRef.current) clearInterval(pollRef.current);
          setStatus('⚠ 보고서 생성 시간이 초과되었습니다. 수동으로 확인하세요.');
          setBuilding(false);
          return;
        }
        try {
          const s = await reportApi.getStatus();
          const data = s.data as { status: string; output_dir?: string; error?: string };
          if (data.status === 'error') {
            if (pollRef.current) clearInterval(pollRef.current);
            setStatus('❌ ' + (data.error ?? '보고서 생성 실패'));
            setBuilding(false);
          } else if (data.status === 'done' && data.output_dir) {
            if (pollRef.current) clearInterval(pollRef.current);
            setStatus(`✅ 보고서 저장 완료: ${data.output_dir}`);
            setBuilding(false);
          }
        } catch (e: unknown) {
          if (pollRef.current) clearInterval(pollRef.current);
          setStatus('❌ ' + getErrorMessage(e));
          setBuilding(false);
        }
      }, 1000);
    } catch (e: unknown) {
      setStatus('❌ ' + getErrorMessage(e));
      setBuilding(false);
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
        <label style={{ display: 'block', marginBottom: '4px', fontWeight: 500 }}>Index Year (연도)</label>
        <input
          type="number"
          value={year}
          onChange={e => setYear(Number(e.target.value))}
          min={2002} max={2030}
          style={{ padding: '8px', border: '1px solid #ccc', borderRadius: '4px', width: '100%', boxSizing: 'border-box' }}
        />
      </div>
      <button
        onClick={build}
        disabled={building}
        style={{ padding: '10px 24px', background: building ? '#999' : '#003087', color: 'white', border: 'none', borderRadius: '4px', cursor: building ? 'not-allowed' : 'pointer' }}
      >
        {building ? '생성 중...' : 'Build Report Package'}
      </button>
      {status && (
        <p style={{ marginTop: '1rem', padding: '0.75rem', background: status.startsWith('❌') ? '#fff3f3' : '#f8f9fa', borderRadius: '4px', color: status.startsWith('❌') ? '#8b0000' : 'inherit' }}>
          {status}
        </p>
      )}
    </div>
  );
}
