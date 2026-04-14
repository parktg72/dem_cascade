import React from 'react';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import DBConnection from './pages/DBConnection';
import CohortBuilder from './pages/CohortBuilder';
import Extractor from './pages/Extractor';
import Analysis from './pages/Analysis';
import ReportBuilder from './pages/ReportBuilder';

const navStyle: React.CSSProperties = {
  padding: '0.75rem 1.5rem',
  background: '#003087',
  display: 'flex',
  alignItems: 'center',
  gap: '1.5rem',
};

const linkStyle: React.CSSProperties = {
  color: 'rgba(255,255,255,0.8)',
  textDecoration: 'none',
  fontSize: '14px',
  fontWeight: 500,
};

const activeLinkStyle: React.CSSProperties = {
  ...linkStyle,
  color: 'white',
  borderBottom: '2px solid white',
  paddingBottom: '2px',
};

const NAV_LINKS: Array<[string, string]> = [
  ['/', 'Dashboard'],
  ['/db', 'DB Connection'],
  ['/cohort', 'Cohort Builder'],
  ['/extract', 'Extractor'],
  ['/analysis', 'Analysis'],
  ['/report', 'Report'],
];

export default function App() {
  return (
    <BrowserRouter>
      <nav style={navStyle}>
        <span style={{ color: 'white', fontWeight: 700, fontSize: '16px', marginRight: '1rem' }}>
          Cascade of Care
        </span>
        {NAV_LINKS.map(([path, label]) => (
          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            style={({ isActive }: { isActive: boolean }) => isActive ? activeLinkStyle : linkStyle}
          >
            {label}
          </NavLink>
        ))}
      </nav>
      <main style={{ minHeight: 'calc(100vh - 48px)', background: '#ffffff' }}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/db" element={<DBConnection />} />
          <Route path="/cohort" element={<CohortBuilder />} />
          <Route path="/extract" element={<Extractor />} />
          <Route path="/analysis" element={<Analysis />} />
          <Route path="/report" element={<ReportBuilder />} />
        </Routes>
      </main>
    </BrowserRouter>
  );
}
