import { useMemo, useState } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:5000/api';

export function App() {
  const [token, setToken] = useState('');
  const [email, setEmail] = useState('student@example.com');
  const [password, setPassword] = useState('password123');
  const [subject, setSubject] = useState('Algebra II');
  const [sessionId, setSessionId] = useState(null);
  const [syllabus, setSyllabus] = useState([]);
  const [selectedTopics, setSelectedTopics] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [message, setMessage] = useState('');

  const authHeaders = useMemo(() => ({ Authorization: `Bearer ${token}` }), [token]);

  const signup = async () => {
    const res = await fetch(`${API_BASE}/auth/signup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    setMessage(`Signup: ${res.status}`);
  };

  const login = async () => {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    const body = await res.json();
    setToken(body.access_token || '');
    setMessage(body.access_token ? 'Logged in.' : 'Login failed.');
  };

  const createSession = async () => {
    const res = await fetch(`${API_BASE}/sessions`, {
      method: 'POST',
      headers: { ...authHeaders, 'Content-Type': 'application/json' },
      body: JSON.stringify({ subject }),
    });
    const body = await res.json();
    setSessionId(body.id);
    setMessage(`Session ${body.id} created.`);
  };

  const loadSyllabus = async () => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}/syllabus`, {
      method: 'POST',
      headers: authHeaders,
    });
    const body = await res.json();
    setSyllabus(body.syllabus || []);
  };

  const generateQuestions = async () => {
    await fetch(`${API_BASE}/sessions/${sessionId}/questions/generate`, {
      method: 'POST',
      headers: { ...authHeaders, 'Content-Type': 'application/json' },
      body: JSON.stringify({ topics: selectedTopics, minimum: 10 }),
    });
    const res = await fetch(`${API_BASE}/sessions/${sessionId}/questions`, { headers: authHeaders });
    const body = await res.json();
    setQuestions(body);
    setMessage(`Loaded ${body.length} questions.`);
  };

  const toggleTopic = (topic) => {
    setSelectedTopics((prev) =>
      prev.includes(topic) ? prev.filter((t) => t !== topic) : [...prev, topic]
    );
  };

  return (
    <div className="container">
      <h1>SuperTutor</h1>
      <p className="message">{message}</p>
      <section>
        <h2>1) Sign up / Login</h2>
        <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="email" />
        <input value={password} type="password" onChange={(e) => setPassword(e.target.value)} placeholder="password" />
        <button onClick={signup}>Sign up</button>
        <button onClick={login}>Login</button>
      </section>

      <section>
        <h2>2) Create Session</h2>
        <input value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="subject" />
        <button onClick={createSession} disabled={!token}>Create</button>
        {sessionId && <p>Session ID: {sessionId}</p>}
      </section>

      <section>
        <h2>3) Syllabus</h2>
        <button onClick={loadSyllabus} disabled={!sessionId}>Generate Syllabus</button>
        {syllabus.map((topic) => (
          <label key={topic} className="topic-item">
            <input type="checkbox" checked={selectedTopics.includes(topic)} onChange={() => toggleTopic(topic)} />
            {topic}
          </label>
        ))}
      </section>

      <section>
        <h2>4) Questions</h2>
        <button onClick={generateQuestions} disabled={!selectedTopics.length}>Generate Questions</button>
        <ol>
          {questions.map((q) => (
            <li key={q.id}>{q.prompt}</li>
          ))}
        </ol>
      </section>
    </div>
  );
}
