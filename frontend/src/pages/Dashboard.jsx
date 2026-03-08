import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts'
import { Scale, Database, GitBranch, MessageSquare, TrendingUp, Clock } from 'lucide-react'
import { getStats } from '../services/api'

const activityData = [
  { name: 'Mon', queries: 45, contradictions: 12 },
  { name: 'Tue', queries: 52, contradictions: 8 },
  { name: 'Wed', queries: 38, contradictions: 15 },
  { name: 'Thu', queries: 65, contradictions: 20 },
  { name: 'Fri', queries: 48, contradictions: 14 },
  { name: 'Sat', queries: 22, contradictions: 5 },
  { name: 'Sun', queries: 18, contradictions: 3 },
]

const recentActivity = [
  { id: 1, query: 'Privacy rights in digital surveillance', type: 'Contradiction Check', time: '2 min ago', status: 'Complete' },
  { id: 2, query: 'Constitutional law precedents', type: 'Precedent Search', time: '15 min ago', status: 'Complete' },
  { id: 3, query: 'Free speech vs. hate speech', type: 'Case Comparison', time: '32 min ago', status: 'Complete' },
  { id: 4, query: 'Evolution of due process', type: 'Legal Evolution', time: '1 hr ago', status: 'Complete' },
]

const MetricCard = ({ icon: Icon, title, value, trend, delay }) => (
  <motion.div
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ delay }}
    className="card"
  >
    <div className="flex items-start justify-between">
      <div>
        <p className="text-sm text-gray-500 mb-1">{title}</p>
        <p className="text-2xl font-bold text-gray-900">{value}</p>
        {trend && (
          <p className={`text-xs mt-1 ${trend > 0 ? 'text-green-600' : 'text-red-600'}`}>
            {trend > 0 ? '+' : ''}{trend}% from last week
          </p>
        )}
      </div>
      <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center">
        <Icon className="w-5 h-5 text-primary" />
      </div>
    </div>
  </motion.div>
)

export default function Dashboard() {
  const [stats, setStats] = useState({
    total_cases: 0,
    contradictions_detected: 0,
    queries_processed: 0,
    active_courts: 0,
  })

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await getStats()
        setStats(data)
      } catch (error) {
        console.error('Failed to fetch stats:', error)
      }
    }
    fetchStats()
  }, [])

  return (
    <div className="space-y-6">
      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard icon={Database} title="Total Cases Indexed" value={stats.total_cases} trend={12} delay={0.05} />
        <MetricCard icon={GitBranch} title="Contradictions Detected" value={stats.contradictions_detected} trend={8} delay={0.1} />
        <MetricCard icon={MessageSquare} title="Queries Processed" value={stats.queries_processed} trend={24} delay={0.15} />
        <MetricCard icon={Scale} title="Active Courts" value={stats.active_courts} delay={0.2} />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Activity Chart */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25 }}
          className="card"
        >
          <h3 className="text-lg font-semibold mb-4">Weekly Activity</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={activityData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="name" stroke="#6B7280" fontSize={12} />
                <YAxis stroke="#6B7280" fontSize={12} />
                <Tooltip contentStyle={{ background: '#fff', border: '1px solid #E5E7EB', borderRadius: '8px' }} />
                <Bar dataKey="queries" name="Queries" fill="#1e3a5f" radius={[4, 4, 0, 0]} />
                <Bar dataKey="contradictions" name="Contradictions" fill="#c9912e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        {/* Recent Activity */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="card"
        >
          <h3 className="text-lg font-semibold mb-4">Recent Analysis Activity</h3>
          <div className="space-y-4">
            {recentActivity.map((activity, index) => (
              <motion.div
                key={activity.id}
                initial={{ opacity: 0, x: -16 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.35 + index * 0.05 }}
                className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
              >
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 bg-primary/10 rounded-lg flex items-center justify-center">
                    <TrendingUp className="w-4 h-4 text-primary" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-900">{activity.query}</p>
                    <p className="text-xs text-gray-500">{activity.type}</p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-xs text-gray-500">{activity.time}</p>
                  <span className="inline-flex items-center gap-1 text-xs text-green-600">
                    <Clock className="w-3 h-3" />
                    {activity.status}
                  </span>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>
      </div>

      {/* Quick Stats */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4 }}
        className="card"
      >
        <h3 className="text-lg font-semibold mb-4">Contradiction Trend</h3>
        <div className="h-48">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={activityData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="name" stroke="#6B7280" fontSize={12} />
              <YAxis stroke="#6B7280" fontSize={12} />
              <Tooltip contentStyle={{ background: '#fff', border: '1px solid #E5E7EB', borderRadius: '8px' }} />
              <Line type="monotone" dataKey="contradictions" stroke="#c9912e" strokeWidth={2} dot={{ fill: '#c9912e', strokeWidth: 2 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </motion.div>
    </div>
  )
}
