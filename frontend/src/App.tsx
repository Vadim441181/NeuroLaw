import { Navigate, Route, Routes } from 'react-router';
import AppLayout from './common/AppLayout';
import Login from './pages/auth/LoginPage';

import CheckHistory from './pages/lawyer/CheckHistoryPage';
import CheckResults from './pages/lawyer/CheckResultPage';
import Dashboard from './pages/lawyer/DashboardPage';
import DocumentCheck from './pages/lawyer/DocumentCheckPage';
import DocumentUpload from './pages/lawyer/DocumentUploadPage';
import VersionCompare from './pages/lawyer/VersionComparePage';

import AdminUsers from './pages/admin/AdminUsersPage';
import CorporateRequirements from './pages/admin/CorporateRequirementsPage';
import SedIntegrations from './pages/admin/SedIntegrationsPage';
import ActivateAccountPage from './pages/auth/ActivateAccountPage';

export default function App() {
    return (
        <Routes>
            <Route path="/" element={<Navigate to="/login" replace />} />
            <Route path="/login" element={<Login />} />
            <Route path="/activate" element={<ActivateAccountPage />} />

            <Route element={<AppLayout role="lawyer" />}>
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/upload" element={<DocumentUpload />} />
                <Route path="/check" element={<DocumentCheck />} />
                <Route path="/history" element={<CheckHistory />} />
                <Route path="/compare" element={<VersionCompare />} />
                <Route path="/history/:checkId" element={<CheckResults />} />
            </Route>

            <Route element={<AppLayout role="admin" />}>
                <Route path="/admin/users" element={<AdminUsers />} />
                <Route path="/admin/requirements" element={<CorporateRequirements />} />
                <Route path="/admin/integrations" element={<SedIntegrations />} />
            </Route>
        </Routes>
    );
}