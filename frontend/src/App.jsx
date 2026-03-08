import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import QueryAnalysis from './pages/QueryAnalysis'
import CaseDatabase from './pages/CaseDatabase'
import ContradictionGraph from './pages/ContradictionGraph'
import AgentLogs from './pages/AgentLogs'
import LegalChatbot from './pages/LegalChatbot'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="query" element={<QueryAnalysis />} />
          <Route path="cases" element={<CaseDatabase />} />
          <Route path="graph" element={<ContradictionGraph />} />
          <Route path="logs" element={<AgentLogs />} />
          <Route path="chatbot" element={<LegalChatbot />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
