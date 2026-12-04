import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { errorHandler } from '../utils/errorHandler';

const API_BASE_URL = import.meta.env.VITE_AWVS_BASE_URL;

const TERMINAL_STATUSES = new Set(['completed', 'failed', 'stopped']);
const POLL_INTERVAL_MS = 2500;

const formatJson = (value: any): string => {
  if (value === null || value === undefined) return '';
  if (typeof value === 'string') {
    try {
      return JSON.stringify(JSON.parse(value), null, 2);
    } catch {
      return value;
    }
  }
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
};

const formatObservation = (step: any): string => {
  if (!step?.observation) return '';

  if (step.action_name === 'send_request') {
    try {
      const data = JSON.parse(step.observation);
      const lines: string[] = [];
      if (data.status_code !== undefined) lines.push(`Status: ${data.status_code}`);
      if (data.url) lines.push(`URL: ${data.url}`);
      if (data.location) lines.push(`Location: ${data.location}`);
      if (data.content_length !== undefined) {
        lines.push(`Content-Length: ${data.content_length}`);
      }
      if (data.error) lines.push(`Error: ${data.error}`);
      const body = data.body_excerpt ?? data.response_excerpt;
      return lines.join('\n') + (body ? `\n\n${body}` : '');
    } catch {
      // Fall through to the generic formatter.
    }
  }

  return formatJson(step.observation);
};

const Attacks: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [lab, setLab] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [scanId, setScanId] = useState<number | null>(null);
  const [scanStatus, setScanStatus] = useState<string>('');
  const [steps, setSteps] = useState<any[]>([]);
  const [reportId, setReportId] = useState<number | null>(null);

  const [starting, setStarting] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [stopRequested, setStopRequested] = useState(false);
  const [promptInput, setPromptInput] = useState('');
  const [interacting, setInteracting] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);

  const pollRef = useRef<number | null>(null);
  const pollBusyRef = useRef(false);
  const lastStepNumberRef = useRef(0);
  const activeScanIdRef = useRef<number | null>(null);
  const traceEndRef = useRef<HTMLDivElement | null>(null);

  const authHeaders = () => ({
    Authorization: `Bearer ${localStorage.getItem('auth')}`,
  });

  const stopPolling = () => {
    if (pollRef.current) {
      window.clearTimeout(pollRef.current);
      pollRef.current = null;
    }
  };

  const fetchSteps = async (
    activeScanId: number,
    sinceStep = 0,
    replace = false
  ) => {
    const response = await axios.get(`${API_BASE_URL}/scans/${activeScanId}/steps`, {
      headers: authHeaders(),
      params: sinceStep > 0 ? { since_step: sinceStep } : undefined,
    });

    const incoming = response.data.steps || [];
    setScanStatus(response.data.status);
    setReportId(response.data.report_id ?? null);

    if (replace) {
      setSteps(incoming);
      lastStepNumberRef.current = incoming.length
        ? incoming[incoming.length - 1].step_number
        : 0;
    } else if (incoming.length > 0) {
      setSteps((prev) => {
        const known = new Set(prev.map((step) => step.id));
        const merged = [...prev, ...incoming.filter((step: any) => !known.has(step.id))];
        merged.sort((a: any, b: any) => a.step_number - b.step_number);
        return merged;
      });
      const highestIncoming = Math.max(
        ...incoming.map((step: any) => step.step_number)
      );
      lastStepNumberRef.current = Math.max(
        lastStepNumberRef.current,
        highestIncoming
      );
    }

    if (TERMINAL_STATUSES.has(response.data.status)) {
      setStopRequested(false);
      stopPolling();
    }
  };

  const schedulePoll = (activeScanId: number) => {
    stopPolling();
    pollRef.current = window.setTimeout(
      () => pollStatus(activeScanId),
      POLL_INTERVAL_MS
    );
  };

  const pollStatus = async (activeScanId: number) => {
    stopPolling();

    if (activeScanIdRef.current !== activeScanId) {
      return;
    }

    if (document.hidden) {
      // Resume from the visibilitychange handler when the tab comes back.
      return;
    }

    if (pollBusyRef.current) {
      schedulePoll(activeScanId);
      return;
    }

    pollBusyRef.current = true;
    try {
      const response = await axios.get(
        `${API_BASE_URL}/scans/${activeScanId}/status`,
        { headers: authHeaders() }
      );
      const status = response.data.status;
      setScanStatus(status);
      setReportId(response.data.report_id ?? null);

      if (response.data.latest_step_number > lastStepNumberRef.current) {
        await fetchSteps(activeScanId, lastStepNumberRef.current);
      }

      if (TERMINAL_STATUSES.has(status)) {
        setStopRequested(false);
        stopPolling();
        return;
      }
    } catch (err: any) {
      const statusCode = err?.response?.status;
      if (statusCode === 401 || statusCode === 403 || statusCode === 404) {
        setError(errorHandler(err));
        stopPolling();
        return;
      }
      // Keep polling through transient failures; the UI stays usable.
      console.error('Failed to poll scan status', err);
    } finally {
      pollBusyRef.current = false;
    }

    if (activeScanIdRef.current === activeScanId) {
      schedulePoll(activeScanId);
    }
  };

  useEffect(() => {
    const fetchLab = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/labs/${id}`, {
          headers: authHeaders(),
        });
        setLab(response.data);
      } catch (err) {
        setError(errorHandler(err));
      } finally {
        setLoading(false);
      }
    };
    fetchLab();

    return () => {
      activeScanIdRef.current = null;
      stopPolling();
    };
  }, [id]);

  useEffect(() => {
    if (scanStatus === 'pending' || scanStatus === 'running') {
      traceEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }, [steps.length, scanStatus]);

  useEffect(() => {
    const handleVisibilityChange = () => {
      if (!document.hidden && activeScanIdRef.current) {
        pollStatus(activeScanIdRef.current);
      }
    };
    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleStartAI = async () => {
    setStarting(true);
    setError('');
    setSteps([]);
    setReportId(null);
    setStopRequested(false);
    lastStepNumberRef.current = 0;
    activeScanIdRef.current = null;
    stopPolling();

    try {
      const response = await axios.post(
        `${API_BASE_URL}/scans/ai/run`,
        {
          lab_id: Number(id),
          attack_type: 'ai_autonomous',
        },
        { headers: authHeaders() }
      );
      const newScanId = response.data.id;
      setScanId(newScanId);
      activeScanIdRef.current = newScanId;
      setScanStatus(response.data.status);

      await fetchSteps(newScanId, 0, true);
      schedulePoll(newScanId);
    } catch (err) {
      setError(errorHandler(err));
    } finally {
      setStarting(false);
    }
  };

  const handleStop = async () => {
    if (!scanId) return;
    setStopping(true);
    setError('');
    try {
      const response = await axios.post(
        `${API_BASE_URL}/scans/${scanId}/stop`,
        {},
        { headers: authHeaders() }
      );
      if (response.data.report_id) {
        setReportId(response.data.report_id);
      }
      if (response.data.status === 'stopping') {
        setStopRequested(true);
      } else {
        setScanStatus(response.data.status);
        setStopRequested(false);
        stopPolling();
      }
      await pollStatus(scanId);
    } catch (err) {
      setError(errorHandler(err));
    } finally {
      setStopping(false);
    }
  };

  const handleInteract = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!scanId || !promptInput.trim()) return;
    setInteracting(true);
    setError('');
    try {
      const response = await axios.post(
        `${API_BASE_URL}/scans/${scanId}/interact`,
        { message: promptInput.trim() },
        { headers: authHeaders() }
      );
      const allSteps = response.data.steps || [];
      setSteps(allSteps);
      lastStepNumberRef.current = allSteps.length
        ? allSteps[allSteps.length - 1].step_number
        : 0;
      setScanStatus(response.data.status);
      setReportId(response.data.report_id ?? null);
      setPromptInput('');
    } catch (err) {
      setError(errorHandler(err));
    } finally {
      setInteracting(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!scanId) return;
    if (reportId) {
      navigate(`/report/${reportId}`);
      return;
    }
    setGeneratingReport(true);
    setError('');
    try {
      const response = await axios.post(
        `${API_BASE_URL}/scans/${scanId}/report`,
        {},
        { headers: authHeaders() }
      );
      navigate(`/report/${response.data.report_id}`);
    } catch (err) {
      setError(errorHandler(err));
    } finally {
      setGeneratingReport(false);
    }
  };

  if (loading) {
    return (
      <div className="page-loading">
        <div className="loading-spinner-wrap">
          <svg className="loading-spinner" viewBox="0 0 24 24">
            <circle className="spinner-circle"></circle>
            <path className="spinner-path"></path>
          </svg>
          <p className="loading-text">Loading AI Security Analyst...</p>
        </div>
      </div>
    );
  }

  const findingsCount = steps.filter((s) => s.role === 'finding').length;
  const isRunning = scanStatus === 'pending' || scanStatus === 'running';

  const observationLabel = (step: any) => {
    switch (step.action_name) {
      case 'map_surface':
        return 'Recon output';
      case 'send_request':
        return 'HTTP response';
      case 'record_finding':
        return 'Recorded evidence';
      case 'finish':
        return 'Final summary';
      default:
        return 'Output';
    }
  };

  return (
    <div className="attacks-page">
      <div className="attacks-container">
        <div className="page-header-row">
          <div>
            <h1 className="page-title">AI Security Analyst</h1>
            <p className="page-subtitle" style={{ marginBottom: 0 }}>
              Autonomous reconnaissance, hypothesis testing, and proof-of-concept verification for {lab?.name || `lab ${id}`}.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.75rem' }}>
            {lab?.external_url && (
              <a
                href={lab.external_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-outline btn-sm"
              >
                Explore Target Site ↗
              </a>
            )}
            <button onClick={() => navigate(`/lab/${id}`)} className="btn btn-outline btn-sm">
              Back to Lab
            </button>
          </div>
        </div>

        {error && (
          <div className="alert alert-error" style={{ marginBottom: '1.25rem' }}>
            <div className="alert-content">
              <strong className="alert-title">Error: </strong>
              <span className="alert-message">{error}</span>
            </div>
          </div>
        )}

        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <div className="card-body" style={{ display: 'flex', flexWrap: 'wrap', gap: '1rem', alignItems: 'center', justifyContent: 'space-between' }}>
            <p className="info-text" style={{ margin: 0 }}>
              {lab?.description || 'Run autonomous AI analysis against this lab target.'}
            </p>

            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', flexWrap: 'wrap' }}>
              <button
                onClick={handleStartAI}
                disabled={starting || isRunning}
                className="btn btn-primary"
              >
                {starting || isRunning ? 'AI Analyzing...' : scanId ? 'Re-run AI Attack' : 'Start AI Attack'}
              </button>

              {isRunning && (
                <button
                  onClick={handleStop}
                  disabled={stopping || stopRequested}
                  className="btn btn-danger"
                >
                  {stopping || stopRequested ? 'Stopping...' : 'Stop Testing'}
                </button>
              )}

              {scanId && !isRunning && (
                <button
                  onClick={handleGenerateReport}
                  disabled={generatingReport}
                  className="btn btn-success"
                >
                  {generatingReport
                    ? 'Generating Report...'
                    : reportId
                    ? 'View Structured Report'
                    : 'Generate Structured Report'}
                </button>
              )}
            </div>
          </div>
        </div>

        {scanId && (
          <div className="card">
            <div className="card-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 className="card-title">
                Live Agent Trace (Scan #{scanId})
              </h2>
              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                <span className={`badge ${findingsCount > 0 ? 'badge-danger' : 'badge-neutral'}`}>
                  {findingsCount} Finding{findingsCount === 1 ? '' : 's'}
                </span>
                <span className={`badge ${scanStatus === 'completed' ? 'badge-success' : scanStatus === 'failed' ? 'badge-danger' : scanStatus === 'stopped' ? 'badge-neutral' : 'badge-warning'}`}>
                  {scanStatus}
                </span>
              </div>
            </div>

            <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {steps.length === 0 && (
                <p className="info-text">
                  {isRunning
                    ? `Initializing reconnaissance against ${lab?.external_url}...`
                    : 'No agent activity has been recorded for this scan.'}
                </p>
              )}

              {steps.map((step) => {
                const isFinding = step.role === 'finding';
                const isUser = step.role === 'user';
                const isSendRequest = step.action_name === 'send_request';
                const requestLine = isSendRequest && step.action_input
                  ? `${step.action_input.method || 'GET'} ${step.action_input.path || '/'}` +
                    `${step.action_input.params ? ` | query=${JSON.stringify(step.action_input.params)}` : ''}` +
                    `${step.action_input.data ? ` | body=${JSON.stringify(step.action_input.data)}` : ''}`
                  : '';

                return (
                  <div
                    key={step.id}
                    className={`trace-step${isFinding ? ' is-finding' : isUser ? ' is-user' : ''}`}
                  >
                    <div className="trace-step-meta">
                      <strong className="trace-step-title">
                        Step {step.step_number} / {step.phase} {step.action_name ? `(${step.action_name})` : ''}
                      </strong>
                      <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', alignItems: 'center' }}>
                        {step.created_at && (
                          <span className="trace-step-time">
                            {new Date(step.created_at).toLocaleTimeString()}
                          </span>
                        )}
                        {isFinding && step.action_input?.severity && (
                          <span className="badge badge-danger">{step.action_input.severity}</span>
                        )}
                        {step.log_id && (
                          <span className="badge badge-neutral">Log #{step.log_id}</span>
                        )}
                      </div>
                    </div>

                    {step.thought && (
                      <p className="trace-step-body">
                        {isUser && <strong>You: </strong>}
                        {step.thought}
                      </p>
                    )}

                    {isFinding && step.action_input && (
                      <div className="trace-step-body">
                        <p>
                          <strong className="trace-finding-title">{step.action_input.title}</strong>{' '}
                          {step.action_input.endpoint && (
                            <code className="inline-code">{step.action_input.endpoint}</code>
                          )}
                        </p>
                        {step.action_input.category && (
                          <p><strong>Category:</strong> {step.action_input.category}</p>
                        )}
                        {step.action_input.technical_explanation && (
                          <p><strong>Technical explanation:</strong> {step.action_input.technical_explanation}</p>
                        )}
                        {step.action_input.poc_summary && (
                          <p><strong>Evidence:</strong> {step.action_input.poc_summary}</p>
                        )}
                        {step.action_input.remediation && (
                          <p className="trace-remediation">
                            <strong>Remediation:</strong> {step.action_input.remediation}
                          </p>
                        )}
                      </div>
                    )}

                    {requestLine && (
                      <pre className="code-block trace-code" style={{ marginTop: '0.5rem' }}>
                        <code>{requestLine}</code>
                      </pre>
                    )}

                    {step.observation && !isUser && (
                      <div className="trace-output">
                        <span className="trace-output-label">{observationLabel(step)}</span>
                        <pre className="code-block trace-code">
                          <code>{formatObservation(step)}</code>
                        </pre>
                      </div>
                    )}
                  </div>
                );
              })}

              <div ref={traceEndRef} />

              {!isRunning && (
                <form onSubmit={handleInteract} style={{ display: 'flex', gap: '0.75rem', marginTop: '0.5rem' }}>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="Ask the AI to explain a finding or test a specific endpoint/input..."
                    value={promptInput}
                    onChange={(e) => setPromptInput(e.target.value)}
                    disabled={interacting}
                    style={{ flex: 1 }}
                  />
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={interacting || !promptInput.trim()}
                  >
                    {interacting ? 'Sending...' : 'Ask / Steer AI'}
                  </button>
                </form>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Attacks;
