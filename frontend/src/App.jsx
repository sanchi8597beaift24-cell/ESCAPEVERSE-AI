
import { Routes, Route, Navigate, useLocation } from 'react-router-dom'

import LandingPage from './pages/LandingPage'
import AboutAI from './pages/AboutAI'
import ExploreRooms from './pages/dashboard/ExploreRooms'

import Login from './pages/auth/Login'
import Signup from './pages/auth/Signup'

import DashboardLayout from './layouts/DashboardLayout'
import Dashboard from './pages/dashboard/Dashboard'
import FeaturePage from './pages/dashboard/FeaturePage'

import NewGame from './pages/game/NewGame'
import Gameplay from './pages/game/Gameplay'

function ProtectedDashboard() {
  const location = useLocation()
  if (!localStorage.getItem('access_token')) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }
  return <DashboardLayout />
}

function App() {
  return (
    <Routes>
      {/* Public website pages */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/explore" element={<ExploreRooms />} />
      <Route path="/about-ai" element={<AboutAI />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />

      {/* Dashboard and its separate pages */}
      <Route path="/dashboard" element={<ProtectedDashboard />}>
        <Route index element={<Dashboard />} />
        <Route path="explore" element={<ExploreRooms />} />
        <Route path="new-game" element={<NewGame />} />
<Route path="gameplay" element={<Gameplay />} />
        <Route path="ai-assistant" element={<FeaturePage />} />
        <Route path="history" element={<FeaturePage />} />
        <Route path="achievements" element={<FeaturePage />} />
        <Route path="leaderboard" element={<FeaturePage />} />
        <Route path="profile" element={<FeaturePage />} />
        <Route path="settings" element={<FeaturePage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
