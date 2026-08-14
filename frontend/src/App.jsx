import React, { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import { RotateCcw } from 'lucide-react'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const STATUS_ICON = { covered: '🟢', partial: '🟡', gap: '🔴' }
const STATUS_LABEL = { covered: 'Covered', partial: 'Partially Covered', gap: 'Learning Gap' }

function Badge({ status }) {
  const colors = { covered: '#d4edda', partial: '#fff3cd', gap: '#f8d7da' }
  return (
    <span style={{ background: colors[status], padding: '3px 10px', borderRadius: 12, fontSize: 13, fontWeight: 600 }}>
      {STATUS_ICON[status]} {STATUS_LABEL[status]}
    </span>
  )
}

function AssessmentTab({ onAnalyze }) {
  const [subject, setSubject] = useState('')
  const [topicsRaw, setTopicsRaw] = useState('')
  const [knowledge, setKnowledge] = useState('')
  const [examDate, setExamDate] = useState('')
  const [hours, setHours] = useState('2')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [confMap, setConfMap] = useState({})

  const topics = topicsRaw.split('\n').map(t => t.trim()).filter(Boolean)
  const handleConf = (topic, val) => setConfMap(prev => ({ ...prev, [topic]: val }))

  const submit = async () => {
    if (!topics.length || !knowledge.trim()) {
      setError('Please enter at least one topic and your knowledge statement.')
      return
    }
    setError('')
    setLoading(true)
    try {
      await onAnalyze({ subject, topics, knowledge_text: knowledge, confidence_map: confMap, exam_date: examDate, daily_hours: parseFloat(hours) || 2 })
    } catch {
      setError('Analysis failed. Is the backend running?')
    }
    setLoading(false)
  }

  return (
    <div className="tab-content">
      <h2>📋 Syllabus Assessment</h2>
      <p className="subtitle">Enter your syllabus and tell us what you know.</p>

      <label>Subject / Course Name</label>
      <input className="field" value={subject} onChange={e => setSubject(e.target.value)} placeholder="e.g. Deep Learning" />

      <label>Syllabus Topics <span className="hint">(one per line)</span></label>
      <textarea className="field" rows={7} value={topicsRaw} onChange={e => setTopicsRaw(e.target.value)}
        placeholder={"Neural Networks\nCNN\nRNN\nLSTM\nGRU\nAutoencoders\nGANs"} />

      {topics.length > 0 && (
        <div className="conf-section">
          <label>Confidence per Topic <span className="hint">(optional — helps accuracy)</span></label>
          {topics.map(t => (
            <div key={t} className="conf-row">
              <span className="conf-topic">{t}</span>
              {['high', 'medium', 'low', 'none'].map(lvl => (
                <button key={lvl}
                  className={`conf-btn ${confMap[t] === lvl ? 'active-' + lvl : ''}`}
                  onClick={() => handleConf(t, lvl)}>
                  {lvl}
                </button>
              ))}
            </div>
          ))}
        </div>
      )}

      <label>Your Current Knowledge <span className="hint">(describe what you know in plain text)</span></label>
      <textarea className="field" rows={4} value={knowledge} onChange={e => setKnowledge(e.target.value)}
        placeholder="I am confident in Neural Networks and CNN. I have basic knowledge of RNN. I haven't studied LSTM, GRU, Autoencoders or GANs." />

      <div className="row-2">
        <div>
          <label>Exam Date</label>
          <input className="field" type="date" value={examDate} onChange={e => setExamDate(e.target.value)} />
        </div>
        <div>
          <label>Daily Study Hours</label>
          <input className="field" type="number" min="0.5" max="12" step="0.5" value={hours} onChange={e => setHours(e.target.value)} />
        </div>
      </div>

      {error && <p className="error">{error}</p>}

      <button className="btn-primary" onClick={submit} disabled={loading}>
        {loading ? '⏳ Analyzing...' : '🔍 Analyze My Preparation'}
      </button>
    </div>
  )
}

function DashboardTab({ result, onUpdateProgress }) {
  if (!result) return <div className="tab-content empty">Run an assessment first.</div>

  const { coverage_percentage, covered, partial, gaps, priority, analysis } = result
  const ring = Math.round(coverage_percentage)
  const ringColor = ring >= 70 ? '#28a745' : ring >= 40 ? '#ffc107' : '#dc3545'

  return (
    <div className="tab-content">
      <h2>📊 Syllabus Coverage Dashboard</h2>

      <div className="coverage-ring-wrap">
        <svg width="120" height="120" viewBox="0 0 120 120">
          <circle cx="60" cy="60" r="50" fill="none" stroke="#e9ecef" strokeWidth="12" />
          <circle cx="60" cy="60" r="50" fill="none" stroke={ringColor} strokeWidth="12"
            strokeDasharray={`${ring * 3.14} 314`}
            strokeLinecap="round"
            transform="rotate(-90 60 60)" />
          <text x="60" y="65" textAnchor="middle" fontSize="22" fontWeight="700" fill={ringColor}>{ring}%</text>
        </svg>
        <p className="coverage-label">Overall Coverage</p>
      </div>

      <div className="summary-cards">
        <div className="card green"><span className="card-num">{covered.length}</span><span>🟢 Covered</span></div>
        <div className="card yellow"><span className="card-num">{partial.length}</span><span>🟡 Partial</span></div>
        <div className="card red"><span className="card-num">{gaps.length}</span><span>🔴 Gaps</span></div>
      </div>

      {priority.length > 0 && (
        <div className="section">
          <h3>🎯 Priority Study Order</h3>
          <ol className="priority-list">
            {priority.map((t, i) => <li key={i}>{t}</li>)}
          </ol>
        </div>
      )}

      <div className="section">
        <h3>📚 Topic Breakdown</h3>
        <table className="topic-table">
          <thead>
            <tr><th>Topic</th><th>Status</th><th>Similarity</th><th>Confidence</th><th>Update</th></tr>
          </thead>
          <tbody>
            {analysis.map((item, i) => (
              <tr key={i}>
                <td>{item.topic}</td>
                <td><Badge status={item.status} /></td>
                <td>{(item.similarity * 100).toFixed(0)}%</td>
                <td>{item.confidence}</td>
                <td>
                  <select defaultValue={item.status}
                    onChange={e => onUpdateProgress(item.topic, e.target.value)}
                    className="status-select">
                    <option value="covered">🟢 Covered</option>
                    <option value="partial">🟡 Partial</option>
                    <option value="gap">🔴 Gap</option>
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function StudyPlanTab({ plan, onGenerate, loading, hasAnalysis }) {
  return (
    <div className="tab-content">
      <h2>📅 Personalized Study Plan</h2>
      {!hasAnalysis && <p className="hint-box">💡 Run an assessment first, then come back to generate your plan.</p>}
      {hasAnalysis && !plan && (
        <>
          <p className="subtitle">Generate a day-by-day plan based on your gaps and exam date.</p>
          <button className="btn-primary" onClick={onGenerate} disabled={loading}>
            {loading ? '⏳ Generating...' : '✨ Generate Study Plan'}
          </button>
        </>
      )}
      {plan && (
        <>
          <button className="btn-secondary" onClick={onGenerate} disabled={loading} style={{ marginBottom: 16 }}>
            🔄 Regenerate
          </button>
          <pre className="plan-text">{plan}</pre>
        </>
      )}
    </div>
  )
}

function AIAssistantTab({ sessionId, hasAnalysis }) {
  const [messages, setMessages] = useState([
    { role: 'assistant', text: "Hi! I'm your PrepWise AI assistant. Ask me anything about your study plan, gaps, or what to study next." }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const endRef = useRef(null)

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const send = async () => {
    if (!input.trim() || !sessionId) return
    const msg = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: msg }])
    setLoading(true)
    try {
      const res = await axios.post(`${API}/chat`, { session_id: sessionId, message: msg })
      setMessages(prev => [...prev, { role: 'assistant', text: res.data.reply }])
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', text: 'Sorry, I could not reach the server.' }])
    }
    setLoading(false)
  }

  const suggestions = [
    "What should I study next?",
    "Why is LSTM marked as a gap?",
    "I completed RNN. Update my progress.",
    "I only have 2 hours today. What should I study?",
  ]

  return (
    <div className="tab-content chat-tab">
      <h2>🤖 AI Study Assistant</h2>
      {!hasAnalysis && <p className="hint-box">💡 Run an assessment first for personalized answers.</p>}

      <div className="chat-messages-box">
        {messages.map((m, i) => (
          <div key={i} className={`chat-msg ${m.role}`}>
            <span className="chat-avatar">{m.role === 'assistant' ? '🤖' : '🎓'}</span>
            <div className="chat-bubble">{m.text}</div>
          </div>
        ))}
        {loading && (
          <div className="chat-msg assistant">
            <span className="chat-avatar">🤖</span>
            <div className="chat-bubble typing-dots"><span /><span /><span /></div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div className="suggestions">
        {suggestions.map((s, i) => (
          <button key={i} className="suggestion-chip" onClick={() => setInput(s)}>{s}</button>
        ))}
      </div>

      <div className="chat-input-row">
        <input className="chat-input-field" value={input} onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && send()}
          placeholder="Ask anything about your preparation..." />
        <button className="btn-send" onClick={send} disabled={loading || !input.trim()}>↑</button>
      </div>
    </div>
  )
}

export default function App() {
  const [tab, setTab] = useState('assessment')
  const [sessionId, setSessionId] = useState(null)
  const [result, setResult] = useState(null)
  const [plan, setPlan] = useState('')
  const [planLoading, setPlanLoading] = useState(false)
  const initialized = useRef(false)

  useEffect(() => {
    if (!initialized.current) {
      initialized.current = true
      axios.post(`${API}/start`).then(r => setSessionId(r.data.session_id)).catch(() => {})
    }
  }, [])

  const handleAnalyze = async (payload) => {
    const res = await axios.post(`${API}/analyze`, { session_id: sessionId, ...payload })
    setResult(res.data)
    setPlan('')
    setTab('dashboard')
  }

  const handleGeneratePlan = async () => {
    if (!result) { setTab('assessment'); return }
    setPlanLoading(true)
    try {
      const res = await axios.post(`${API}/study-plan`, { session_id: sessionId })
      setPlan(res.data.error ? `Error: ${res.data.error}` : res.data.study_plan || 'No plan returned.')
    } catch { setPlan('Failed to generate plan. Is the backend running?') }
    setPlanLoading(false)
  }

  const handleUpdateProgress = async (topic, status) => {
    try {
      const res = await axios.post(`${API}/update-progress`, { session_id: sessionId, topic, status })
      setResult(prev => ({
        ...prev,
        coverage_percentage: res.data.coverage_percentage,
        analysis: res.data.analysis,
        covered: res.data.analysis.filter(t => t.status === 'covered'),
        partial: res.data.analysis.filter(t => t.status === 'partial'),
        gaps: res.data.analysis.filter(t => t.status === 'gap'),
        priority: [
          ...res.data.analysis.filter(t => t.status === 'gap').sort((a, b) => a.similarity - b.similarity),
          ...res.data.analysis.filter(t => t.status === 'partial').sort((a, b) => a.similarity - b.similarity),
        ].map(t => t.topic),
      }))
    } catch {}
  }

  const reset = () => {
    setResult(null); setPlan(''); setTab('assessment')
    axios.post(`${API}/start`).then(r => setSessionId(r.data.session_id)).catch(() => {})
  }

  const TABS = [
    { id: 'assessment', label: '📋 Assessment' },
    { id: 'dashboard', label: '📊 Dashboard' },
    { id: 'plan', label: '📅 Study Plan' },
    { id: 'assistant', label: '🤖 AI Assistant' },
  ]

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-inner">
          <div className="logo-area">
            <span className="logo-icon">🎓</span>
            <span className="logo-text">PrepWise</span>
            <span className="logo-sub">Syllabus Gap Agent</span>
          </div>
          <button className="reset-btn" onClick={reset} title="Start Over"><RotateCcw size={18} /></button>
        </div>
        <nav className="tabs-nav">
          {TABS.map(t => (
            <button key={t.id} className={`tab-btn ${tab === t.id ? 'active' : ''}`} onClick={() => setTab(t.id)}>
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      <main className="app-main">
        {tab === 'assessment' && <AssessmentTab onAnalyze={handleAnalyze} />}
        {tab === 'dashboard' && <DashboardTab result={result} onUpdateProgress={handleUpdateProgress} />}
        {tab === 'plan' && <StudyPlanTab plan={plan} onGenerate={handleGeneratePlan} loading={planLoading} hasAnalysis={!!result} />}
        {tab === 'assistant' && <AIAssistantTab sessionId={sessionId} hasAnalysis={!!result} />}
      </main>
    </div>
  )
}
