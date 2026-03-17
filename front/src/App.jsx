import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Layout } from './components/Layout';
import { ROUTES } from './config';

import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { Home } from './pages/Home';
import { Learn } from './pages/Learn';
import { My } from './pages/My';
import { JobManagement } from './pages/JobManagement';
import { EditJob } from './pages/EditJob';
import { InterviewRecords } from './pages/InterviewRecords';
import { MyCollections } from './pages/MyCollections';
import { Report } from './pages/Report';
import { Interview } from './pages/Interview';

// ---------- 路由与入口 ----------
function RequireAuth({ children }) {
  const { isLoggedIn } = useAuth();
  if (!isLoggedIn) return <Navigate to={ROUTES.LOGIN} replace />;
  return children;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path={ROUTES.LOGIN} element={<Login />} />
          <Route path={ROUTES.REGISTER} element={<Register />} />

          <Route path={ROUTES.HOME} element={<Layout />}>
            <Route index element={<RequireAuth><Home /></RequireAuth>} />
            {/* 使用slice(1)来去掉前导斜杠,从完整路径中提取出相对路径 */}
            <Route path={ROUTES.LEARN.slice(1)} element={<RequireAuth><Learn /></RequireAuth>} />
            <Route path={ROUTES.MY.slice(1)} element={<RequireAuth><My /></RequireAuth>} />
            <Route path={ROUTES.JOB_MANAGEMENT.slice(1)} element={<RequireAuth><JobManagement /></RequireAuth>} />
            <Route path={ROUTES.EDIT_JOB.slice(1)} element={<RequireAuth><EditJob /></RequireAuth>} />
            <Route path={ROUTES.EDIT_JOB_ID.slice(1)} element={<RequireAuth><EditJob /></RequireAuth>} />
            <Route path={ROUTES.INTERVIEW_RECORDS.slice(1)} element={<RequireAuth><InterviewRecords /></RequireAuth>} />
            <Route path={ROUTES.MY_COLLECTIONS.slice(1)} element={<RequireAuth><MyCollections /></RequireAuth>} />
            <Route path={ROUTES.REPORT.slice(1)} element={<RequireAuth><Report /></RequireAuth>} />
            <Route path={ROUTES.INTERVIEW.slice(1)} element={<RequireAuth><Interview /></RequireAuth>} />
          </Route>

          <Route path="*" element={<Navigate to={ROUTES.HOME} replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
