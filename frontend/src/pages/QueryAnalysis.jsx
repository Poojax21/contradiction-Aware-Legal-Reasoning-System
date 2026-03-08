import { useState } from 'react'
import { motion } from 'framer-motion'
import { Search, Filter, Loader2, AlertCircle, CheckCircle, Scale, BookOpen, GitCompare, Clock } from 'lucide-react'
import { analyzeQuery } from '../services/api'
import ReactMarkdown from 'react-markdown'

const queryTypes = [
  { id: 'contradiction_check', name: 'Contradiction Check', description: 'Detect contradictions between court judgments' },
  { id: 'precedent_search', name: 'Precedent Search', description: 'Find relevant legal precedents' },
  { id: 'case_comparison', name: 'Case Comparison', description: 'Compare multiple cases' },
  { id: 'legal_evolution', name: 'Legal Evolution', description: 'Analyze legal interpretation over time' },
]

const jurisdictions = [
  { id: 'India', name: 'India' },
  { id: 'US', name: 'United States' },
  { id: 'UK', name: 'United Kingdom' },
  { id: 'Global', name: 'Global' },
]

export default function QueryAnalysis() {
  const [query, setQuery] = useState('')
  const [queryType, setQueryType] = useState('contradiction_check')
  const [jurisdiction, setJurisdiction] = useState('')
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setError(null)
    setResults(null)

    try {
      const data = await analyzeQuery(query, queryType, jurisdiction || null, 5)
      setResults(data)
    } catch (err) {
      setError(err.message || 'Failed to analyze query')
    } finally {
      setLoading(false)
    }
  }

  // Get all relationship analyses - uses all_relationships for the full picture
  const getConflicts = () => {
    if (!results) return []
    return results.all_relationships || results.conflicts || results.contradictions || []
  }

  // Get contradiction verdict
  const getVerdict = () => {
    if (!results) return 'UNKNOWN'
    const raw = results.contradiction_verdict || 'UNKNOWN'
    // Extract just YES/NO/UNKNOWN from "CONTRADICTION EXISTS: YES" format
    if (raw.includes(':')) return raw.split(':').pop().trim()
    return raw
  }

  // Check if verdict is UNKNOWN
  const isVerdictUnknown = () => {
    const verdict = getVerdict()
    return verdict.includes('UNKNOWN')
  }

  // Check if there are actual contradictions
  const hasContradictions = () => {
    const conflicts = getConflicts()
    return conflicts.some(c => c.relationship_type === 'doctrinal_contradiction' || c.contradiction_exists === true)
  }

  // Render query-type-specific content
  const renderQueryTypeContent = () => {
    if (!results) return null

    switch (queryType) {
      case 'contradiction_check':
        return renderContradictionCheck()
      case 'precedent_search':
        return renderPrecedentSearch()
      case 'case_comparison':
        return renderCaseComparison()
      case 'legal_evolution':
        return renderLegalEvolution()
      default:
        return renderGeneralContent()
    }
  }

  // Render Contradiction Check specific content
  const renderContradictionCheck = () => {
    const conflicts = getConflicts()
    const verdict = getVerdict()
    const hasConflict = conflicts.length > 0 && conflicts.some(c => c.relationship_type === 'doctrinal_contradiction' || c.contradiction_exists === true)
    const isUnknown = isVerdictUnknown()

    return (
      <>
        {/* 2. Overall Verdict - Dynamic from API */}
        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">2. Contradiction Verdict</h4>
          <div className={`p-4 rounded-lg ${isUnknown ? 'bg-gray-50 border border-gray-300' : hasConflict ? 'bg-amber-50 border border-amber-200' : 'bg-green-50 border border-green-200'}`}>
            <div className="flex items-center gap-2 mb-2">
              {isUnknown ? (
                <AlertCircle className="w-6 h-6 text-gray-600" />
              ) : hasConflict ? (
                <AlertCircle className="w-6 h-6 text-amber-600" />
              ) : (
                <CheckCircle className="w-6 h-6 text-green-600" />
              )}
              <span className={`text-lg font-bold ${isUnknown ? 'text-gray-800' : hasConflict ? 'text-amber-800' : 'text-green-800'}`}>
                Contradiction Exists: {verdict}
              </span>
            </div>
            <p className="text-sm text-gray-700">
              {results.recommendation || (isUnknown ? 'Insufficient information to determine contradiction.' : 'Analyzing relationship between cases...')}
            </p>
          </div>
        </div>

        {/* 3. Conflict Table - Dynamic from API */}
        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">3. Conflict Analysis</h4>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-100">
                <tr>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Case 1</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Case 2</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Relationship</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Severity</th>
                </tr>
              </thead>
              <tbody>
                {conflicts.length > 0 ? (
                  conflicts.map((c, i) => (
                    <tr key={i} className="border-b">
                      <td className="px-4 py-3 text-gray-800">{c.case_1 || c.cases_involved?.[0] || '-'}</td>
                      <td className="px-4 py-3 text-gray-800">{c.case_2 || c.cases_involved?.[1] || '-'}</td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-1 rounded text-xs font-medium ${c.relationship_type === 'doctrinal_contradiction' ? 'bg-red-100 text-red-700' :
                          c.relationship_type === 'contextual_balancing' ? 'bg-blue-100 text-blue-700' :
                            c.relationship_type === 'interpretational_difference' ? 'bg-yellow-100 text-yellow-700' :
                              c.relationship_type === 'contextual_application' ? 'bg-teal-100 text-teal-700' :
                                c.relationship_type === 'proportionality_application' ? 'bg-purple-100 text-purple-700' :
                                  c.relationship_type === 'different_principles' ? 'bg-slate-100 text-slate-700' :
                                    'bg-gray-100 text-gray-700'
                          }`}>
                          {c.relationship_label || c.relationship_type?.replace(/_/g, ' ') || 'unknown'}
                        </span>
                      </td>
                      <td className="px-4 py-3 capitalize">{c.severity === 'none' ? 'N/A' : c.severity || 'N/A'}</td>
                    </tr>
                  ))
                ) : (
                  <tr className="border-b">
                    <td colSpan="4" className="px-4 py-3 text-center text-gray-500">
                      {isUnknown ? 'Unable to determine relationships - insufficient information' : 'No conflicts detected in the analyzed cases'}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* 3.1 Key Legal Doctrines & Principle */}
        <div className="mb-6 grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-white border rounded-lg p-4 shadow-sm">
            <h4 className="text-md font-semibold text-gray-800 mb-3 flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-primary" />
              Key Legal Doctrines Identified
            </h4>
            <div className="flex flex-wrap gap-2">
              {results.doctrines_identified?.length > 0 ? (
                results.doctrines_identified.map((doc, idx) => (
                  <span key={idx} className="bg-primary/10 text-primary px-3 py-1 rounded-full text-sm font-medium border border-primary/20">
                    {doc}
                  </span>
                ))
              ) : (
                <span className="text-sm text-gray-500">No doctrines identified.</span>
              )}
            </div>
          </div>

          <div className="bg-gradient-to-br from-indigo-50 to-blue-50 border border-indigo-100 rounded-lg p-4 shadow-sm">
            <h4 className="text-md font-semibold text-indigo-900 mb-2 flex items-center gap-2">
              <Scale className="w-4 h-4 text-indigo-600" />
              Key Principle Extracted
            </h4>
            <p className="text-sm text-indigo-800 font-medium italic">
              "{results.extracted_principle || 'No principle extracted.'}"
            </p>
          </div>
        </div>

        {/* 3.2 Confidence Scores */}
        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-gray-600" />
            Analysis Confidence Metrics
          </h4>
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-white border rounded-lg p-4 flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500 font-medium">Contradiction Probability</p>
                <p className="text-2xl font-bold text-gray-800">{results.confidence_score?.contradiction_probability || 0}%</p>
              </div>
              <div className="w-12 h-12 rounded-full border-4 border-amber-400 flex items-center justify-center">
                <span className="text-xs font-bold text-amber-600">PROB</span>
              </div>
            </div>

            <div className="bg-white border rounded-lg p-4 flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500 font-medium">Confidence in Analysis</p>
                <p className="text-2xl font-bold text-green-600">{results.confidence_score?.analysis_confidence || 0}%</p>
              </div>
              <div className="w-12 h-12 rounded-full border-4 border-green-400 flex items-center justify-center bg-green-50">
                <CheckCircle className="w-5 h-5 text-green-500" />
              </div>
            </div>
          </div>
        </div>

        {/* 3.3 Reasoning Graph & Timeline */}
        <div className="mb-6 grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Reasoning Graph */}
          <div className="bg-white border rounded-lg p-4 shadow-sm">
            <h4 className="text-md font-semibold text-gray-800 mb-4 flex items-center gap-2">
              <GitCompare className="w-4 h-4 text-blue-600" />
              Legal Reasoning Graph
            </h4>
            <div className="flex flex-col items-center justify-center space-y-2 py-4">
              {results.reasoning_graph?.length > 0 ? (
                results.reasoning_graph.map((node, idx) => (
                  <div key={idx} className="flex flex-col items-center w-full">
                    {idx === 0 && (
                      <div className="bg-slate-800 text-white text-xs px-4 py-2 rounded shadow-md font-medium text-center max-w-[250px] truncate">
                        {node.from_case}
                      </div>
                    )}

                    <div className="flex flex-col items-center my-2">
                      <div className="w-px h-6 bg-blue-300"></div>
                      <div className="bg-blue-50 border border-blue-200 text-blue-700 text-[10px] px-2 py-0.5 rounded-full z-10 -my-3 uppercase tracking-wider font-semibold">
                        {node.relation}
                      </div>
                      <div className="w-px h-6 bg-blue-300"></div>
                      <div className="w-0 h-0 border-l-[4px] border-l-transparent border-t-[6px] border-t-blue-400 border-r-[4px] border-r-transparent"></div>
                    </div>

                    <div className="bg-slate-800 text-white text-xs px-4 py-2 rounded shadow-md font-medium text-center max-w-[250px] truncate">
                      {node.to_case}
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-sm text-gray-500 italic py-8 text-center bg-gray-50 rounded-lg w-full">
                  Not enough sequential cases to build a graph.
                </div>
              )}
            </div>
          </div>

          {/* Timeline View */}
          <div className="bg-white border rounded-lg p-4 shadow-sm">
            <h4 className="text-md font-semibold text-gray-800 mb-4 flex items-center gap-2">
              <Clock className="w-4 h-4 text-purple-600" />
              Doctrine Evolution Timeline
            </h4>
            <div className="space-y-4 pl-2">
              {results.timeline?.length > 0 ? (
                results.timeline.map((t, i) => (
                  <div key={i} className="flex gap-4">
                    <div className="flex flex-col items-center">
                      <div className="w-2 h-2 rounded-full bg-purple-500 mt-1.5"></div>
                      {i < results.timeline.length - 1 && <div className="w-px h-full bg-purple-200 my-1"></div>}
                    </div>
                    <div className="pb-2">
                      <span className="text-xs font-bold text-purple-700 bg-purple-100 px-2 py-0.5 rounded mr-2">{t.year}</span>
                      <span className="text-sm font-semibold text-gray-800">{t.case_name}</span>
                      <p className="text-xs mt-1 text-gray-500 flex items-center gap-1">
                        <span className="inline-block w-1.5 h-1.5 rounded-full bg-gray-400"></span>
                        {t.doctrine}
                      </p>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-sm text-gray-500 italic">Timeline data unavailable.</div>
              )}
            </div>
          </div>
        </div>

        {/* 4. Analysis - Dynamic from API */}
        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">4. Analysis</h4>
          <div className="bg-blue-50 rounded-lg p-4 prose prose-sm max-w-none prose-indigo text-gray-700">
            {results.analysis ? (
              <ReactMarkdown>{results.analysis}</ReactMarkdown>
            ) : (
              <p className="italic">
                {isUnknown ? 'Insufficient analysis available to determine contradiction. Further legal analysis is required.' : 'No analysis available'}
              </p>
            )}
          </div>
        </div>

        {/* 5. Final Conclusion - Dynamic from API */}
        <div className="mb-4">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">5. Conclusion</h4>
          <div className={`p-4 rounded-lg ${isUnknown
            ? 'bg-gray-50 border-l-4 border-gray-400'
            : hasConflict
              ? 'bg-amber-50 border-l-4 border-amber-500'
              : 'bg-green-50 border-l-4 border-green-500'
            }`}>
            <p className="text-sm text-gray-800 font-medium">
              {isUnknown
                ? 'Insufficient information to determine contradiction. Further legal analysis is required.'
                : hasConflict
                  ? `Found ${conflicts.length} relationship(s) between cases. ${results.recommendation || ''}`
                  : results.recommendation || 'The analyzed cases do not contain doctrinal contradictions.'}
            </p>
          </div>
        </div>
      </>
    )
  }

  // Render Precedent Search specific content
  const renderPrecedentSearch = () => {
    const precedents = results.precedent_list || []
    const binding = results.binding_authority_count || 0

    return (
      <>
        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">2. Precedent Summary</h4>
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div className="bg-blue-50 rounded-lg p-4">
              <p className="text-2xl font-bold text-blue-700">{results.total_precedents || 0}</p>
              <p className="text-sm text-gray-600">Total Precedents</p>
            </div>
            <div className="bg-green-50 rounded-lg p-4">
              <p className="text-2xl font-bold text-green-700">{binding}</p>
              <p className="text-sm text-gray-600">Binding Authority</p>
            </div>
          </div>
        </div>

        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">3. Precedent List</h4>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-100">
                <tr>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Case</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Court</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Year</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Authority</th>
                </tr>
              </thead>
              <tbody>
                {precedents.length > 0 ? (
                  precedents.map((p, i) => (
                    <tr key={i} className="border-b">
                      <td className="px-4 py-3 text-gray-800">{p.case_name || '-'}</td>
                      <td className="px-4 py-3 text-gray-600">{p.court || '-'}</td>
                      <td className="px-4 py-3 text-gray-600">{p.year || '-'}</td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-1 rounded text-xs font-medium ${p.binding_authority === 'High' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'
                          }`}>
                          {p.binding_authority || 'Persuasive'}
                        </span>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="4" className="px-4 py-3 text-center text-gray-500">No precedents found</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="mb-4">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">4. Recommendation</h4>
          <div className="bg-blue-50 rounded-lg p-4">
            <p className="text-sm text-gray-700">
              {results.recommendation || 'Use binding precedents for strongest legal arguments'}
            </p>
          </div>
        </div>
      </>
    )
  }

  // Render Case Comparison specific content
  const renderCaseComparison = () => {
    const table = results.comparison_table || []
    const similarities = results.similarities || []
    const differences = results.differences || []

    return (
      <>
        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">2. Comparison Table</h4>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-100">
                <tr>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Case</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Court</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Year</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-700">Legal Issue</th>
                </tr>
              </thead>
              <tbody>
                {table.length > 0 ? (
                  table.map((row, i) => (
                    <tr key={i} className="border-b">
                      <td className="px-4 py-3 text-gray-800">{row.case_name || '-'}</td>
                      <td className="px-4 py-3 text-gray-600">{row.court || '-'}</td>
                      <td className="px-4 py-3 text-gray-600">{row.year || '-'}</td>
                      <td className="px-4 py-3 text-gray-600">{row.legal_issue || '-'}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="4" className="px-4 py-3 text-center text-gray-500">No comparison data</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">3. Similarities</h4>
          <div className="bg-green-50 rounded-lg p-4">
            <ul className="list-disc list-inside text-sm text-gray-700">
              {similarities.length > 0 ? (
                similarities.map((s, i) => <li key={i}>{s}</li>)
              ) : (
                <li>No similarities identified</li>
              )}
            </ul>
          </div>
        </div>

        <div className="mb-4">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">4. Differences</h4>
          <div className="bg-red-50 rounded-lg p-4">
            <ul className="list-disc list-inside text-sm text-gray-700">
              {differences.length > 0 ? (
                differences.map((d, i) => <li key={i}>{d}</li>)
              ) : (
                <li>No differences identified</li>
              )}
            </ul>
          </div>
        </div>
      </>
    )
  }

  // Render Legal Evolution specific content
  const renderLegalEvolution = () => {
    const timeline = results.timeline || []
    const landmarks = results.landmark_cases || []

    return (
      <>
        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">2. Timeline</h4>
          <div className="space-y-3">
            {timeline.length > 0 ? (
              timeline.map((t, i) => (
                <div key={i} className="flex items-start gap-3 border-l-2 border-primary pl-4">
                  <span className="text-primary font-bold">{t.year}</span>
                  <div>
                    <p className="font-medium text-gray-800">{t.case_name}</p>
                    <p className="text-sm text-gray-600">{t.court} • {t.doctrine}</p>
                  </div>
                </div>
              ))
            ) : (
              <p className="text-gray-500">No timeline data available</p>
            )}
          </div>
        </div>

        <div className="mb-6">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">3. Landmark Cases</h4>
          <div className="bg-amber-50 rounded-lg p-4">
            <ul className="list-disc list-inside text-sm text-gray-700">
              {landmarks.length > 0 ? (
                landmarks.map((l, i) => <li key={i}>{l}</li>)
              ) : (
                <li>No landmark cases identified</li>
              )}
            </ul>
          </div>
        </div>

        <div className="mb-4">
          <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">4. Current Position</h4>
          <div className="bg-blue-50 rounded-lg p-4">
            <p className="text-sm text-gray-700">
              {results.current_position || results.analysis?.substring(0, 500) || 'Analysis pending...'}
            </p>
            {results.future_trend && (
              <p className="text-sm text-gray-700 mt-2">
                <strong>Future Trend:</strong> {results.future_trend}
              </p>
            )}
          </div>
        </div>
      </>
    )
  }

  // Render general content
  const renderGeneralContent = () => {
    return (
      <div className="mb-4">
        <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">2. Analysis</h4>
        <div className="bg-blue-50 rounded-lg p-4">
          <p className="text-sm text-gray-700 whitespace-pre-wrap">
            {results.analysis || 'No analysis available'}
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Search Form */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="card"
      >
        <h2 className="text-lg font-semibold mb-4">Legal Query Analysis</h2>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Query Input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Legal Query
            </label>
            <textarea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Enter your legal query (e.g., 'Find contradictions in privacy law jurisprudence')"
              className="input-field h-24 resize-none"
            />

            {/* Recommended Queries */}
            <div className="mt-3 text-sm text-gray-500">
              <span className="font-semibold text-gray-600 mr-2 flex items-center gap-1 inline-flex">
                <Search className="w-3 h-3 text-indigo-500" /> Recommendations:
              </span>
              <div className="flex flex-wrap gap-2 mt-2">
                {["internet shutdown and freedom of speech", "Right to privacy vs national security", "Proportionality test in telecom suspension"].map((q, idx) => (
                  <button
                    key={idx}
                    onClick={(e) => {
                      e.preventDefault();
                      setQuery(q);
                    }}
                    className="bg-indigo-50 hover:bg-indigo-100 text-indigo-700 px-3 py-1 rounded-full text-xs transition border border-indigo-100 cursor-pointer text-left focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Query Type & Jurisdiction */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                <Filter className="w-4 h-4 inline mr-1" />
                Query Type
              </label>
              <select
                value={queryType}
                onChange={(e) => setQueryType(e.target.value)}
                className="input-field"
              >
                {queryTypes.map((type) => (
                  <option key={type.id} value={type.id}>
                    {type.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Jurisdiction
              </label>
              <select
                value={jurisdiction}
                onChange={(e) => setJurisdiction(e.target.value)}
                className="input-field"
              >
                <option value="">All Jurisdictions</option>
                {jurisdictions.map((j) => (
                  <option key={j.id} value={j.id}>
                    {j.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="btn-primary w-full flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Analyzing...
              </>
            ) : (
              <>
                <Search className="w-4 h-4" />
                Analyze Query
              </>
            )}
          </button>
        </form>
      </motion.div>

      {/* Error Message */}
      {error && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-start gap-3"
        >
          <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0" />
          <p className="text-sm text-red-700">{error}</p>
        </motion.div>
      )}

      {/* Results */}
      {results && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-4"
        >
          {/* Summary */}
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold">Analysis Results</h3>
              <span className="text-sm text-gray-500">
                {results.cases_retrieved} cases retrieved in {results.processing_time?.toFixed(2)}s
              </span>
            </div>

            {/* 1. Case Overview */}
            <div className="mb-6">
              <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">1. Cases Retrieved</h4>
              <div className="space-y-3">
                {results.retrieved_cases?.length > 0 ? (
                  results.retrieved_cases.map((c, i) => (
                    <div key={i} className="bg-gray-50 rounded-lg p-3 border-l-4 border-primary">
                      <p className="font-medium text-gray-900">
                        <span className="text-primary font-bold">Case {i + 1}:</span> {c.case_name}
                      </p>
                      <p className="text-sm text-gray-600 mt-1">
                        {c.citation} • {c.court} • {c.year}
                      </p>
                      {c.ratio_decidendi && (
                        <p className="text-sm text-gray-500 mt-1 italic">
                          "{c.ratio_decidendi?.substring(0, 150)}..."
                        </p>
                      )}
                    </div>
                  ))
                ) : (
                  <p className="text-gray-500">No cases retrieved</p>
                )}
              </div>
            </div>

            {/* Query-type-specific content */}
            {renderQueryTypeContent()}

          </div>
        </motion.div>
      )}

      {/* Query Type Info */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="card"
      >
        <h3 className="text-sm font-medium text-gray-700 mb-3">Query Types</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {queryTypes.map((type) => (
            <div
              key={type.id}
              className={`p-3 rounded-lg border ${queryType === type.id
                ? 'border-primary bg-primary/5'
                : 'border-gray-200'
                }`}
            >
              <p className="text-sm font-medium text-gray-900">{type.name}</p>
              <p className="text-xs text-gray-500">{type.description}</p>
            </div>
          ))}
        </div>
      </motion.div>
    </div>
  )
}
