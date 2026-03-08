import { useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'

const pageNames = {
  '/': 'Dashboard',
  '/query': 'Query Analysis',
  '/cases': 'Case Database',
  '/graph': 'Contradiction Graph',
  '/logs': 'Agent Logs',
  '/chatbot': 'Legal Assistant',
}

export default function Header() {
  const location = useLocation()
  const pageName = pageNames[location.pathname] || 'Dashboard'
  
  return (
    <header className="bg-white border-b border-gray-200 px-6 py-4">
      <motion.div 
        initial={{ opacity: 0, y: -12 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-xl font-semibold text-gray-900">{pageName}</h1>
          <p className="text-sm text-gray-500">
            AI-Powered Legal Research Platform
          </p>
        </div>
        
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 text-sm text-gray-500">
            <span className="w-2 h-2 bg-green-500 rounded-full"></span>
            System Online
          </div>
        </div>
      </motion.div>
    </header>
  )
}
