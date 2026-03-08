import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Search, Filter, Loader2, ExternalLink, Scale } from 'lucide-react'
import { getCases } from '../services/api'

const courts = ['Supreme Court', 'High Court', 'House of Lords', 'Court of Appeals', 'District Court']

export default function CaseDatabase() {
  const [cases, setCases] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [court, setCourt] = useState('')
  const [year, setYear] = useState('')
  const [jurisdiction, setJurisdiction] = useState('')
  const [selectedCase, setSelectedCase] = useState(null)

  useEffect(() => {
    fetchCases()
  }, [search, court, year, jurisdiction])

  const fetchCases = async () => {
    setLoading(true)
    try {
      const data = await getCases(search, court, year, jurisdiction, 50)
      setCases(data)
    } catch (error) {
      console.error('Failed to fetch cases:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Search & Filters */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="card"
      >
        <div className="flex flex-col md:flex-row gap-4">
          <div className="flex-1">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search cases..."
                className="input-field pl-10"
              />
            </div>
          </div>
          <select
            value={court}
            onChange={(e) => setCourt(e.target.value)}
            className="input-field w-full md:w-40"
          >
            <option value="">All Courts</option>
            {courts.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <select
            value={year}
            onChange={(e) => setYear(e.target.value)}
            className="input-field w-full md:w-32"
          >
            <option value="">All Years</option>
            {[2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015].map((y) => (
              <option key={y} value={y}>{y}</option>
            ))}
          </select>
          <select
            value={jurisdiction}
            onChange={(e) => setJurisdiction(e.target.value)}
            className="input-field w-full md:w-40"
          >
            <option value="">All Jurisdictions</option>
            <option value="India">India</option>
            <option value="US">United States</option>
            <option value="UK">United Kingdom</option>
          </select>
        </div>
      </motion.div>

      {/* Results */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Cases List */}
        <div className="lg:col-span-2 space-y-3">
          {loading ? (
            <div className="card flex items-center justify-center h-64">
              <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
            </div>
          ) : cases.length === 0 ? (
            <div className="card flex items-center justify-center h-64">
              <p className="text-gray-500">No cases found</p>
            </div>
          ) : (
            cases.map((c, i) => (
              <motion.div
                key={c.case_id}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.03 }}
                onClick={() => setSelectedCase(c)}
                className={`card cursor-pointer hover:shadow-card-hover transition-all ${
                  selectedCase?.case_id === c.case_id ? 'ring-2 ring-primary' : ''
                }`}
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <h3 className="font-medium text-gray-900">{c.case_name}</h3>
                    <div className="flex items-center gap-2 mt-1 text-sm text-gray-500">
                      <Scale className="w-3 h-3" />
                      {c.court}
                      <span>•</span>
                      {c.year}
                      <span>•</span>
                      {c.jurisdiction}
                    </div>
                    {c.citation && (
                      <p className="text-xs text-gray-400 mt-1">{c.citation}</p>
                    )}
                  </div>
                  <ExternalLink className="w-4 h-4 text-gray-400" />
                </div>
                {c.doctrine && (
                  <div className="mt-2">
                    <span className="text-xs bg-primary/10 text-primary px-2 py-1 rounded">
                      {c.doctrine}
                    </span>
                  </div>
                )}
              </motion.div>
            ))
          )}
        </div>

        {/* Case Details */}
        <div className="card h-fit sticky top-6">
          {selectedCase ? (
            <div>
              <h3 className="font-semibold text-lg mb-4">{selectedCase.case_name}</h3>
              <div className="space-y-3">
                <div>
                  <p className="text-xs text-gray-500 uppercase">Court</p>
                  <p className="text-sm">{selectedCase.court}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500 uppercase">Year</p>
                  <p className="text-sm">{selectedCase.year}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500 uppercase">Citation</p>
                  <p className="text-sm">{selectedCase.citation || 'N/A'}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500 uppercase">Jurisdiction</p>
                  <p className="text-sm">{selectedCase.jurisdiction}</p>
                </div>
                {selectedCase.judges && selectedCase.judges.length > 0 && (
                  <div>
                    <p className="text-xs text-gray-500 uppercase">Judges</p>
                    <p className="text-sm">{selectedCase.judges.join(', ')}</p>
                  </div>
                )}
                {selectedCase.facts && (
                  <div>
                    <p className="text-xs text-gray-500 uppercase">Facts</p>
                    <p className="text-sm text-gray-600">{selectedCase.facts}</p>
                  </div>
                )}
                {selectedCase.ratio_decidendi && (
                  <div>
                    <p className="text-xs text-gray-500 uppercase">Ratio Decidendi</p>
                    <p className="text-sm text-gray-600">{selectedCase.ratio_decidendi}</p>
                  </div>
                )}
                {selectedCase.doctrine && (
                  <div>
                    <p className="text-xs text-gray-500 uppercase">Doctrine</p>
                    <p className="text-sm">{selectedCase.doctrine}</p>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="text-center py-8">
              <Scale className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <p className="text-gray-500 text-sm">Select a case to view details</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
