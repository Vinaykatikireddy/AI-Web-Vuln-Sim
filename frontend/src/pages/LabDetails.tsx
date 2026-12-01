import React, { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import axios from 'axios'
import { errorHandler } from '../utils/errorHandler'

const LabDetails: React.FC = () => {
    const API_BASE_URL = import.meta.env.VITE_AWVS_BASE_URL;
    const { id } = useParams<{ id: string }>()
    const navigate = useNavigate()
    const [lab, setLab] = useState<any>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState('')
    const [togglingComplete, setTogglingComplete] = useState(false)
    const [toggleError, setToggleError] = useState('')

    useEffect(() => {
        const fetchLab = async () => {
            try {
                const response = await axios.get(`${API_BASE_URL}/labs/${id}`, {
                    headers: {
                        'Authorization': `Bearer ${localStorage.getItem('auth')}`
                    }
                })
                setLab(response.data)
            } catch (err: any) {
                setError(errorHandler(err));
            } finally {
                setLoading(false)
            }
        }

        fetchLab()
    }, [id, navigate])

    if (loading) {
        return (
            <div className="page-loading">
                <div className="loading-spinner-wrap">
                    <svg className="loading-spinner" viewBox="0 0 24 24">
                        <circle className="spinner-circle"></circle>
                        <path className="spinner-path"></path>
                    </svg>
                    <p className="loading-text">Loading lab details...</p>
                </div>
            </div>
        )
    }

    if (error) {
        return (
            <div className="alert alert-error">
                <div className="alert-content">
                    <strong className="alert-title">Error: </strong>
                    <span className="alert-message">{error}</span>
                </div>
                <button
                    onClick={() => navigate(-1)}
                    className="btn btn-sm btn-outline"
                >
                    Back to Labs
                </button>
            </div>
        )
    }

    if (!lab) return null

    const handleToggleComplete = async () => {
        setTogglingComplete(true)
        setToggleError('')
        try {
            const response = await axios.post(
                `${API_BASE_URL}/labs/${lab.id}/complete`,
                {},
                {
                    headers: {
                        'Authorization': `Bearer ${localStorage.getItem('auth')}`
                    }
                }
            )
            setLab((prev: any) => ({
                ...prev,
                completed: response.data.completed
            }))
        } catch (err: any) {
            setToggleError(errorHandler(err))
        } finally {
            setTogglingComplete(false)
        }
    }

    const vulnerabilityIcons: Record<string, JSX.Element> = {
        'SQL Injection': <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>,
        'XSS': <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>,
        'IDOR': <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>,
        'File Upload': <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" /></svg>
    }

    const vulnerabilityMap: Record<string, string[]> = {
        'Simple Login': ['SQL Injection'],
        'Blog': ['XSS'],
        'Ecommerce': ['IDOR'],
        'File Upload': ['File Upload']
    }

    const labGuides: Record<string, {
        brand: string
        difficulty: string
        objective: string
        tasks: string[]
        tutor: string
    }> = {
        'Simple Login': {
            brand: 'Northstar workspace',
            difficulty: 'Beginner',
            objective: 'Bypass the sign-in flow and learn how string-built SQL queries turn user input into database instructions.',
            tasks: [
                'Sign in with the demo account: admin / password123.',
                'Try the guide’s authentication bypass and compare the result.',
                'Use the directory search payloads to leak the password column.',
                'Explain how a parameterized query stops the injection.'
            ],
            tutor: 'Open the lab, click “Lab guide”, and use the copy buttons beside each payload.'
        },
        'Blog': {
            brand: 'The Signal',
            difficulty: 'Beginner',
            objective: 'Practice reflected and stored cross-site scripting in a realistic publishing app, then learn the output-encoding fix.',
            tasks: [
                'Search for a normal term and find where it is reflected.',
                'Trigger reflected XSS with the harmless image payload.',
                'Store a test payload in a post and in a comment.',
                'Explain why |safe and unsanitized HTML are dangerous.'
            ],
            tutor: 'The lab guide includes copy-ready payloads and a reset button for the seeded posts.'
        },
        'Ecommerce': {
            brand: 'Arc Supply Co.',
            difficulty: 'Beginner',
            objective: 'Exploit an insecure direct object reference across order history, checkout, and an unprotected operations console.',
            tasks: [
                'Place a normal demo order under the guest account.',
                'Change user_id in the orders URL to read another shopper’s history.',
                'Tamper with the hidden checkout account field.',
                'Open /admin without signing in and explain the missing control.'
            ],
            tutor: 'Use browser developer tools for the checkout mission; the lab guide shows the exact field.'
        },
        'File Upload': {
            brand: 'PixVault',
            difficulty: 'Intermediate',
            objective: 'Test weak file-upload validation and read a safe simulation of how a misconfigured host could turn an upload into code execution.',
            tasks: [
                'Upload a harmless file and open its public link.',
                'Upload a double-extension PHP test file and read the risk report.',
                'Try a script-bearing image and inspect the accepted file.',
                'Open /admin and review the unprotected file listing.'
            ],
            tutor: 'Nothing executes in this lab. The report explains what would happen on an unsafe host.'
        }
    }

    const guide = labGuides[lab.name] || {
        brand: 'Guided target',
        difficulty: 'Beginner',
        objective: 'Explore this deliberately vulnerable target and use the in-app tutor to guide your testing.',
        tasks: [
            'Open the target site.',
            'Click “Lab guide” and read the objective.',
            'Complete the missions and reset the data when finished.'
        ],
        tutor: 'Each target includes an in-app lab guide with payloads and expected observations.'
    }

    const apiUrl = lab.external_url
        ? `${lab.external_url.replace(/\/$/, '')}/api/lab`
        : ''

    return (
        <div className="lab-details-page">
            <div className="lab-details-container">
                <div className="lab-details-content">
                    <div className="page-header-row">
                        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                            <button
                                onClick={() => navigate('/labs')}
                                className="btn-icon"
                                aria-label="Back to labs"
                            >
                                <svg className="icon-back" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 19l-7-7 7-7" />
                                </svg>
                            </button>
                            <h1 className="page-title">{lab.name}</h1>
                        </div>

                        <label
                            className={`lab-complete-toggle ${lab.completed ? 'is-completed' : ''} ${togglingComplete ? 'is-disabled' : ''}`}
                        >
                            <input
                                type="checkbox"
                                className="lab-complete-input"
                                checked={Boolean(lab.completed)}
                                onChange={handleToggleComplete}
                                disabled={togglingComplete}
                            />
                            <span className="lab-complete-box" aria-hidden="true">
                                {lab.completed && (
                                    <svg className="lab-complete-check" viewBox="0 0 20 20" fill="currentColor">
                                        <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                                    </svg>
                                )}
                            </span>
                            <span>
                                {togglingComplete
                                    ? 'Updating...'
                                    : lab.completed
                                    ? 'Completed'
                                    : 'Mark as completed'}
                            </span>
                        </label>
                    </div>
                    {toggleError && (
                        <p className="alert-message" style={{ color: 'var(--color-danger, #f87171)', marginBottom: '1rem' }}>
                            {toggleError}
                        </p>
                    )}

                    <div className="lab-details-grid">
                        <div className="card lab-main-card">
                            <div className="card-body">
                                <div>
                                    <div className="lab-status-banner">
                                        <p className="lab-desc-lead">{lab.description || 'No description available'}</p>
                                    </div>

                                    <div className="info-block">
                                        <h4 className="info-label">Description</h4>
                                        <p className="info-text">{lab.description || 'No detailed description available for this lab.'}</p>
                                    </div>

                                    <div className="lab-actions-bar">
                                        {lab.external_url && (
                                            <a
                                                href={lab.external_url}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                className="btn btn-primary"
                                            >
                                                Open lab ↗
                                            </a>
                                        )}

                                        <Link
                                            to={`/lab/${lab.id}/attacks`}
                                            className="btn btn-outline"
                                        >
                                            Run AI scan
                                        </Link>
                                    </div>
                                </div>

                                <div className="mt-6">
                                    <h3 className="section-heading">Guided practice</h3>
                                    <div className="lab-guide-card">
                                        <div className="lab-guide-head">
                                            <span className="lab-guide-brand">{guide.brand}</span>
                                            <span className="lab-guide-difficulty">{guide.difficulty}</span>
                                        </div>
                                        <p className="info-text">{guide.objective}</p>
                                        <ol className="lab-guide-list">
                                            {guide.tasks.map((task) => (
                                                <li key={task}>{task}</li>
                                            ))}
                                        </ol>
                                        <p className="lab-guide-hint">{guide.tutor}</p>
                                    </div>
                                </div>

                                <div className="mt-6">
                                    <h3 className="section-heading">Vulnerabilities</h3>
                                    <div className="vulnerability-tags">
                                        {(vulnerabilityMap[lab.name] || []).map((vuln) => (
                                            <span key={vuln} className="vuln-tag">
                                                <span className="vuln-icon">{vulnerabilityIcons[vuln]}</span>
                                                <span className="vuln-text">{vuln}</span>
                                            </span>
                                        ))}
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div className="card lab-info-card">
                            <div className="card-header">
                                <h3 className="card-title">Lab Details</h3>
                            </div>
                            <div className="card-body">
                                <div className="info-grid">
                                    <div className="info-item">
                                        <h4 className="info-label">Target URL</h4>
                                        <p className="info-value font-mono">
                                            {lab.external_url ? (
                                                <a
                                                    href={lab.external_url}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="lab-url-link"
                                                >
                                                    {lab.external_url}
                                                </a>
                                            ) : (
                                                'N/A'
                                            )}
                                        </p>
                                    </div>

                                    <div className="info-item">
                                        <h4 className="info-label">Lab Type</h4>
                                        <p className="info-value">Interactive web vulnerability lab</p>
                                    </div>

                                    <div className="info-item">
                                        <h4 className="info-label">Difficulty</h4>
                                        <p className="info-value">{guide.difficulty}</p>
                                    </div>

                                    {apiUrl && (
                                        <div className="info-item">
                                            <h4 className="info-label">Lab API</h4>
                                            <p className="info-value font-mono">
                                                <a
                                                    href={apiUrl}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="lab-url-link"
                                                >
                                                    {apiUrl}
                                                </a>
                                            </p>
                                        </div>
                                    )}
                                </div>

                                <div className="security-notice-box">
                                    <h4 className="notice-title">Security Note</h4>
                                    <p className="notice-text">This target is deliberately vulnerable and isolated. Use only the dummy data inside it, and reset the lab from the in-app guide when you finish.</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default LabDetails
