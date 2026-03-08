import { NavLink } from 'react-router-dom'
import { motion } from 'framer-motion'
import { 
  LayoutDashboard, 
  Search, 
  Database, 
  GitBranch, 
  FileText, 
  MessageSquare,
  Scale
} from 'lucide-react'

const navItems = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { path: '/query', icon: Search, label: 'Query Analysis' },
  { path: '/cases', icon: Database, label: 'Case Database' },
  { path: '/graph', icon: GitBranch, label: 'Contradiction Graph' },
  { path: '/logs', icon: FileText, label: 'Agent Logs' },
  { path: '/chatbot', icon: MessageSquare, label: 'Legal Assistant' },
]

export default function Sidebar() {
  return (
    <aside className="w-56 bg-white border-r border-gray-200 flex flex-col">
      {/* Logo */}
      <div className="p-4 border-b border-gray-200">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
            <Scale className="w-5 h-5 text-white" />
          </div>
          <span className="font-bold text-lg text-gray-900">LegalAI</span>
        </div>
      </div>
      
      {/* Navigation */}
      <nav className="flex-1 p-3 space-y-1">
        {navItems.map((item, index) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `sidebar-item ${isActive ? 'active' : ''}`
            }
          >
            {({ isActive }) => (
              <motion.div
                initial={{ opacity: 0, x: -16 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className="flex items-center gap-3"
              >
                <item.icon className={`w-5 h-5 ${isActive ? 'text-primary' : ''}`} />
                <span className="text-sm">{item.label}</span>
              </motion.div>
            )}
          </NavLink>
        ))}
      </nav>
      
      {/* Footer */}
      <div className="p-3 border-t border-gray-200">
        <div className="text-xs text-gray-400 px-3">
          Legal Reasoning System v1.0
        </div>
      </div>
    </aside>
  )
}
