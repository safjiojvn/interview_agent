import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { Layout } from './components/Layout';
import { ROUTES } from './config';
import { Home } from './pages/Home';
import { Learn } from './pages/Learn';
import { My } from './pages/My';
import { JobManagement } from './pages/JobManagement';
import { PresetJobStaticBackend } from './pages/PresetJobStaticBackend';
import { EditJob } from './pages/EditJob';
import { InterviewRecords } from './pages/InterviewRecords';
import { MyCollections } from './pages/MyCollections';
import { Report } from './pages/Report';
import { Interview } from './pages/Interview';

/** 报告加载动画独立调试页（无需登录/岗位） */
function ReportLoadingDebug() {
  return <Interview debugLoading />;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* 调试路由在 AuthProvider 内、Layout 外，避免鉴权/岗位校验拦截 */}
          <Route path="/debug-report-loading" element={<ReportLoadingDebug />} />

          <Route path={ROUTES.HOME} element={<Layout />}>
            <Route index element={<Home />} />
            <Route path={ROUTES.LEARN.slice(1)} element={<Learn />} />
            <Route path={ROUTES.MY.slice(1)} element={<My />} />
            <Route path={ROUTES.JOB_MANAGEMENT.slice(1)} element={<JobManagement />} />
            <Route path={ROUTES.JOB_STATIC_BACKEND.slice(1)} element={<PresetJobStaticBackend />} />
            <Route path={ROUTES.EDIT_JOB.slice(1)} element={<EditJob />} />
            <Route path={ROUTES.EDIT_JOB_ID.slice(1)} element={<EditJob />} />
            <Route path={ROUTES.INTERVIEW_RECORDS.slice(1)} element={<InterviewRecords />} />
            <Route path={ROUTES.MY_COLLECTIONS.slice(1)} element={<MyCollections />} />
            <Route path={ROUTES.REPORT.slice(1)} element={<Report />} />
            <Route path={ROUTES.INTERVIEW_SESSION.slice(1)} element={<Interview />} />
            <Route path={ROUTES.INTERVIEW.slice(1)} element={<Interview />} />
          </Route>

          <Route path="*" element={<Navigate to={ROUTES.HOME} replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
