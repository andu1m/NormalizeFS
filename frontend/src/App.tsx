import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ThemeProvider } from './theme/ThemeContext';
import { AssistantProvider } from './context/AssistantContext';
import { Layout } from './components/layout/Layout';

// Pages
import { Dashboard } from './pages/Dashboard';
import { Suppliers } from './pages/Suppliers';
import { SupplierDetail } from './pages/SupplierDetail';
import { RiskRadar } from './pages/RiskRadar';
import { Signals } from './pages/Signals';
import { Changes } from './pages/Changes';
import { Assistant } from './pages/Assistant';
import { Analyze } from './pages/Analyze';
import { Compare } from './pages/Compare';

function App() {
  return (
    <ThemeProvider>
      <AssistantProvider>
        <Router>
          <Layout>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/suppliers" element={<Suppliers />} />
              <Route path="/suppliers/:id" element={<SupplierDetail />} />
              <Route path="/compare" element={<Compare />} />
              <Route path="/risk-radar" element={<RiskRadar />} />
              <Route path="/signals" element={<Signals />} />
              <Route path="/changes" element={<Changes />} />
              <Route path="/assistant" element={<Assistant />} />
              <Route path="/analyze" element={<Analyze />} />
            </Routes>
          </Layout>
        </Router>
      </AssistantProvider>
    </ThemeProvider>
  );
}

export default App;

