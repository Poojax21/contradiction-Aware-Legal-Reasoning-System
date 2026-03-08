import { useState } from 'react'
import { motion } from 'framer-motion'
import { FileText, CheckCircle, Clock, Search, ArrowRight } from 'lucide-react'

const mockLogs = [
  {
    id: 1,
    query: 'Find contradictions in privacy law jurisprudence',
    timestamp: '2024-01-15 14:32:15',
    status: 'completed',
    agents: [
      { name: 'Claim Agent', status: 'completed', duration: '1.2s' },
      { name: 'Evidence Agent', status: 'completed', duration: '0.8s' },
      { name: 'Hierarchy Agent', status: 'completed', duration: '0.5s' },
      { name: 'Temporal Agent', status: 'completed', duration: '0.7s' },
      { name: 'Contradiction Detector', status: 'completed', duration: '2.1s' },
    ],
    result: { cases: 5, contradictions: 3 }
  },
  {
    id: 2,
    query: 'Search precedents for digital rights',
    timestamp: '2024-01-15 14:25:42',
    status: 'completed',
    agents: [
      { name: 'Claim Agent', status: 'completed', duration: '1.0s' },
      { name: 'Evidence Agent', status: 'completed', duration: '0.9s' },
      { name: 'Hierarchy Agent', status: 'completed', duration: '0.4s' },
    ],
    result: { cases: 8, contradictions: 0 }
  },
  {
    id: 3,
    query: 'Compare constitutional interpretations',
    timestamp: '2024-01-15 14:18:30',
    status: 'completed',
    agents: [
      { name: 'Claim Agent', status: 'completed', duration: '1.3s' },
      { name: 'Evidence Agent', status: 'completed', duration: '1.1s' },
      { name: 'Verdict Agent', status: 'completed', duration: '0.6s' },
    ],
    result: { cases: 4, contradictions: 1 }
  },
  {
    id: 4,
    query: 'Analyze due process evolution',
    timestamp: '2024-01-15 14:05:22',
    status: 'completed',
    agents: [
      { name: 'Claim Agent', status: 'completed', duration: '1.1s' },
      { name: 'Temporal Agent', status: 'completed', duration: '0.8s' },
      { name: 'Hierarchy Agent', status: 'completed', duration: '0.5s' },
    ],
    result: { cases: 6, contradictions: 2 }
  },
]

const AgentCard = ({ agent, delay }) => (
  <motion.div
    initial={{ opacity: 0, x: -16 }}
    animate={{ opacity: 1, x: 0 }}
    transition={{ delay }}
    className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
  >
    <div className="flex items-center gap-2">
      <CheckCircle className="w-4 h-4 text-green-500" />
      <span className="text-sm font-medium">{agent.name}</span>
    </div>
    <div className="flex items-center gap-3">
      <span className="text-xs text-gray-500">{agent.duration}</span>
      <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded">
        {agent.status}
      </span>
    </div>
  </motion.div>
)

export default function AgentLogs() {
  const [selectedLog, setSelectedLog] = useState(mockLogs[0])

  return (
    <div className="space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <h2 className="text-lg font-semibold mb-1">Agent Reasoning Logs</h2>
        <p className="text-sm text-gray-500">Step-by-step reasoning process for each query</p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Log List */}
        <div className="space-y-3">
          {mockLogs.map((log, index) => (
            <motion.div
              key={log.id}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
              onClick={() => setSelectedLog(log)}
              className={`card cursor-pointer transition-all ${
                selectedLog?.id === log.id ? 'ring-2 ring-primary' : ''
              }`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <Search className="w-4 h-4 text-gray-400" />
                    <span className="text-xs text-gray-500">{log.timestamp}</span>
                  </div>
                  <p className="text-sm font-medium text-gray-900">{log.query}</p>
                  <div className="flex items-center gap-2 mt-2">
                    <span className="text-xs text-gray-500">{log.agents.length} agents</span>
                    <span className="text-xs text-gray-300">•</span>
                    <span className="text-xs text-gray-500">{log.result.cases} cases</span>
                    <span className="text-xs text-gray-300">•</span>
                    <span className="text-xs text-amber-600">{log.result.contradictions} contradictions</span>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-gray-400" />
              </div>
            </motion.div>
          ))}
        </div>

        {/* Log Details */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="lg:col-span-2 card"
        >
          {selectedLog ? (
            <div>
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-semibold">Query Analysis</h3>
                  <p className="text-sm text-gray-500">{selectedLog.query}</p>
                </div>
                <div className="text-right">
                  <span className="inline-flex items-center gap-1 text-xs bg-green-100 text-green-700 px-2 py-1 rounded">
                    <CheckCircle className="w-3 h-3" />
                    {selectedLog.status}
                  </span>
                  <p className="text-xs text-gray-500 mt-1">{selectedLog.timestamp}</p>
                </div>
              </div>

              {/* Processing Steps */}
              <div className="mb-4">
                <h4 className="text-sm font-medium mb-3">Processing Steps</h4>
                <div className="space-y-2">
                  {selectedLog.agents.map((agent, i) => (
                    <AgentCard key={agent.name} agent={agent} delay={0.3 + i * 0.05} />
                  ))}
                </div>
              </div>

              {/* Results Summary */}
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-gray-50 rounded-lg p-4">
                  <p className="text-xs text-gray-500 uppercase mb-1">Cases Retrieved</p>
                  <p className="text-2xl font-bold text-primary">{selectedLog.result.cases}</p>
                </div>
                <div className="bg-amber-50 rounded-lg p-4">
                  <p className="text-xs text-amber-600 uppercase mb-1">Contradictions Found</p>
                  <p className="text-2xl font-bold text-amber-600">{selectedLog.result.contradictions}</p>
                </div>
              </div>

              {/* Agent Descriptions */}
              <div className="mt-4 pt-4 border-t border-gray-200">
                <h4 className="text-sm font-medium mb-3">Agent Descriptions</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {[
                    { name: 'Claim Agent', desc: 'Extracts legal claims from cases' },
                    { name: 'Evidence Agent', desc: 'Finds supporting arguments' },
                    { name: 'Verdict Agent', desc: 'Summarizes court verdict' },
                    { name: 'Hierarchy Agent', desc: 'Checks court level priority' },
                    { name: 'Temporal Agent', desc: 'Analyzes timeline changes' },
                    { name: 'Contradiction Detector', desc: 'Identifies legal contradictions' },
                  ].map((item) => (
                    <div key={item.name} className="text-sm">
                      <span className="font-medium">{item.name}:</span>{' '}
                      <span className="text-gray-500">{item.desc}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-500">
              Select a log to view details
            </div>
          )}
        </motion.div>
      </div>
    </div>
  )
}
