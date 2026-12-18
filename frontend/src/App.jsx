import React, { useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import DashboardLayout from './layouts/DashboardLayout';
import { useLiveSocket } from './hooks/useLiveSocket';
import DashboardPage from './pages/DashboardPage';
import LoginPage from './pages/LoginPage';
import MapPage from './pages/MapPage';
import LocationDetailPage from './pages/LocationDetailPage';
import WeatherAnalyticsPage from './pages/WeatherAnalyticsPage';
import RiverMonitoringPage from './pages/RiverMonitoringPage';
import PredictionsPage from './pages/PredictionsPage';
import ProjectionsPage from './pages/ProjectionsPage';
import AlertsPage from './pages/AlertsPage';
import HistoricalFloodsPage from './pages/HistoricalFloodsPage';
import SensorSimulatorPage from './pages/SensorSimulatorPage';
import ModelPerformancePage from './pages/ModelPerformancePage';
import AdminPage from './pages/AdminPage';
import SettingsPage from './pages/SettingsPage';

export default function App() {
  const [darkMode, setDarkMode] = useState(true);
  const [liveTick, setLiveTick] = useState(0);

  const { connected, streamMode } = useLiveSocket((msg) => {
    if (msg?.event && msg.event !== 'connected') {
      setLiveTick((t) => t + 1);
    }
  });

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="*"
          element={
            <DashboardLayout wsConnected={connected} streamMode={streamMode} darkMode={darkMode} setDarkMode={setDarkMode}>
              <Routes>
                <Route path="/" element={<DashboardPage liveTick={liveTick} />} />
                <Route path="/map" element={<MapPage liveTick={liveTick} />} />
                <Route path="/locations/:id" element={<LocationDetailPage />} />
                <Route path="/weather" element={<WeatherAnalyticsPage liveTick={liveTick} />} />
                <Route path="/rivers" element={<RiverMonitoringPage liveTick={liveTick} />} />
                <Route path="/predictions" element={<PredictionsPage liveTick={liveTick} />} />
                <Route path="/projections" element={<ProjectionsPage />} />
                <Route path="/alerts" element={<AlertsPage liveTick={liveTick} />} />
                <Route path="/historical" element={<HistoricalFloodsPage />} />
                <Route path="/simulator" element={<SensorSimulatorPage liveTick={liveTick} />} />
                <Route path="/models" element={<ModelPerformancePage />} />
                <Route path="/admin" element={<AdminPage />} />
                <Route path="/settings" element={<SettingsPage darkMode={darkMode} setDarkMode={setDarkMode} />} />
              </Routes>
            </DashboardLayout>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}
