import { useState, useEffect } from 'react';
import { api } from './api';
import { ArrowLeft, Play, Box, CheckCircle, XCircle, Clock, Trash2 } from 'lucide-react';

export default function WorkflowDetail({ workflowId, onBack }) {
    const [workflow, setWorkflow] = useState(null);
    const [versions, setVersions] = useState([]);
    const [activeVersion, setActiveVersion] = useState(null);

    const [steps, setSteps] = useState([]);
    const [runs, setRuns] = useState([]);
    const [activeRunId, setActiveRunId] = useState(null);
    const [stepRuns, setStepRuns] = useState([]);

    // Form states
    const [showAddStep, setShowAddStep] = useState(false);
    const [newStep, setNewStep] = useState({
        step_type: 'AI',
        config: '{}',
        input_schema: '{}',
        output_schema: '{}',
        max_retries: 0
    });

    const loadData = async () => {
        try {
            const [wf, vers] = await Promise.all([
                api.getWorkflow(workflowId),
                api.getVersions(workflowId)
            ]);
            setWorkflow(wf);
            setVersions(vers);
            if (vers.length > 0 && !activeVersion) {
                setActiveVersion(vers[vers.length - 1]);
            }
        } catch (e) {
            alert(e.message);
        }
    };

    const loadVersionData = async () => {
        if (!activeVersion) return;
        try {
            const [stps, rns] = await Promise.all([
                api.getSteps(activeVersion.id),
                api.getRuns(activeVersion.id)
            ]);
            setSteps(stps);
            setRuns(rns);
            setActiveRunId(null);
            setStepRuns([]);
        } catch (e) {
            alert(e.message);
        }
    };

    const loadRunDetails = async (runId) => {
        try {
            const srs = await api.getStepRuns(runId);
            setStepRuns(srs);
            setActiveRunId(runId);
        } catch (e) {
            alert(e.message);
        }
    };

    useEffect(() => { loadData(); }, [workflowId]);
    useEffect(() => { loadVersionData(); }, [activeVersion]);

    // Actions
    const handleCreateVersion = async () => {
        const nextNum = versions.length > 0 ? versions[versions.length - 1].version_number + 1 : 1;
        try {
            const v = await api.createVersion(workflowId, nextNum);
            setVersions([...versions, v]);
            setActiveVersion(v);
        } catch (e) {
            alert(e.message);
        }
    };

    const handlePublish = async () => {
        if (!activeVersion) return;
        try {
            const v = await api.publishVersion(activeVersion.id);
            setActiveVersion(v);
            setVersions(versions.map(x => x.id === v.id ? v : x));
        } catch (e) {
            alert(e.message);
        }
    };

    const handleAddStep = async (e) => {
        e.preventDefault();
        if (!activeVersion) return;

        const stepOrder = steps.length + 1;
        try {
            await api.addStep(activeVersion.id, {
                step_order: stepOrder,
                step_type: newStep.step_type,
                config: JSON.parse(newStep.config),
                input_schema: JSON.parse(newStep.input_schema),
                output_schema: JSON.parse(newStep.output_schema),
                max_retries: parseInt(newStep.max_retries)
            });
            setShowAddStep(false);
            loadVersionData();
        } catch (e) {
            alert("Error adding step: " + e.message);
        }
    };

    const handleDeleteStep = async (stepId) => {
        try {
            await api.deleteStep(stepId);
            loadVersionData();
        } catch (e) {
            alert(e.message);
        }
    };

    const handleExecute = async () => {
        if (!activeVersion || !activeVersion.is_published) return;
        try {
            const inputPayloadTemplate = steps.length > 0 && Object.keys(steps[0].input_schema).length > 0
                ? "{\n  // Provide input matching step 1 schema here\n}"
                : "{}";

            const inputStr = prompt("Enter JSON input payload for this run:", inputPayloadTemplate);
            if (!inputStr) return;

            const payload = JSON.parse(inputStr);
            const run = await api.createRun(activeVersion.id, payload);
            await loadVersionData(); // Refresh runs list

            // Execute it
            await api.executeRun(run.id);
            await loadVersionData(); // Refresh to show completed/failed
            await loadRunDetails(run.id); // Show details of the new run
        } catch (e) {
            alert("Execution Error: " + (e.message || "Invalid JSON input"));
        }
    };

    if (!workflow) return <div>Loading...</div>;

    const StateIcon = ({ state }) => {
        if (state === 'COMPLETED') return <CheckCircle size={16} className="badge completed" style={{ border: 0, padding: 0 }} />;
        if (state === 'FAILED') return <XCircle size={16} className="badge failed" style={{ border: 0, padding: 0 }} />;
        if (state === 'RUNNING') return <Play size={16} className="badge running" style={{ border: 0, padding: 0 }} />;
        return <Clock size={16} className="badge pending" style={{ border: 0, padding: 0 }} />;
    };

    return (
        <div>
            <div className="flex-between" style={{ marginBottom: '1.5rem' }}>
                <button className="flex-gap" onClick={onBack}>
                    <ArrowLeft size={16} /> Back
                </button>
                <div style={{ fontSize: 20, fontWeight: 'bold' }}>{workflow.name}</div>
                <div></div>
            </div>

            <div className="grid-2">
                {/* Left Column: Versions & Steps */}
                <div>
                    <div className="panel flex-between" style={{ padding: '12px 16px' }}>
                        <div className="flex-gap">
                            <Box size={18} />
                            <select
                                value={activeVersion?.id || ''}
                                onChange={e => setActiveVersion(versions.find(v => v.id === parseInt(e.target.value)))}
                                style={{ width: 'auto' }}
                            >
                                {versions.map(v => (
                                    <option key={v.id} value={v.id}>
                                        Version {v.version_number} {v.is_published ? '(Published)' : '(Draft)'}
                                    </option>
                                ))}
                            </select>
                        </div>
                        {!workflow.archived && (
                            <button onClick={handleCreateVersion}>+ New Rev</button>
                        )}
                    </div>

                    {activeVersion && (
                        <div className="panel">
                            <div className="flex-between" style={{ marginBottom: '1rem' }}>
                                <h3 style={{ margin: 0 }}>Workflow Steps</h3>
                                {!activeVersion.is_published && (
                                    <button className="primary" onClick={handlePublish} disabled={steps.length === 0}>
                                        Publish Version
                                    </button>
                                )}
                            </div>

                            {steps.map(step => (
                                <div key={step.id} className="step-card">
                                    <div className="flex-between" style={{ marginBottom: 8 }}>
                                        <div className="flex-gap">
                                            <span style={{
                                                display: 'inline-flex', width: 24, height: 24,
                                                background: 'var(--border-color)', borderRadius: '50%',
                                                alignItems: 'center', justifyContent: 'center', fontSize: 12
                                            }}>{step.step_order}</span>
                                            <span className={`badge ${step.step_type.toLowerCase()}`}>{step.step_type}</span>
                                        </div>
                                        {!activeVersion.is_published && (
                                            <button className="danger" onClick={() => handleDeleteStep(step.id)} style={{ padding: '2px 6px' }}>
                                                <Trash2 size={14} />
                                            </button>
                                        )}
                                    </div>
                                    {step.step_type === 'AI' && <div style={{ fontSize: 13, marginBottom: 4 }}>Retry Policy: {step.max_retries} max</div>}
                                    <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                                        Input Schema: {Object.keys(step.input_schema).length > 0 ? 'Defined' : 'Any'} <br />
                                        Output Schema: {Object.keys(step.output_schema).length > 0 ? 'Defined' : 'Any'}
                                    </div>
                                </div>
                            ))}

                            {!activeVersion.is_published && !showAddStep && (
                                <button
                                    style={{ width: '100%', borderStyle: 'dashed', marginTop: 8 }}
                                    onClick={() => setShowAddStep(true)}
                                >
                                    + Add Step
                                </button>
                            )}

                            {showAddStep && (
                                <form className="step-card" onSubmit={handleAddStep} style={{ marginTop: 8, borderColor: 'var(--accent)' }}>
                                    <div style={{ marginBottom: 8 }}>
                                        <label style={{ fontSize: 12 }}>Type</label>
                                        <select value={newStep.step_type} onChange={e => setNewStep({ ...newStep, step_type: e.target.value })}>
                                            <option value="AI">AI</option>
                                            <option value="VALIDATION">VALIDATION</option>
                                            <option value="TRANSFORM">TRANSFORM</option>
                                        </select>
                                    </div>

                                    {newStep.step_type === 'AI' && (
                                        <div style={{ marginBottom: 8 }}>
                                            <label style={{ fontSize: 12 }}>Max Retries</label>
                                            <input type="number" min="0" value={newStep.max_retries} onChange={e => setNewStep({ ...newStep, max_retries: e.target.value })} />
                                        </div>
                                    )}

                                    <div style={{ marginBottom: 8 }}>
                                        <label style={{ fontSize: 12 }}>Config (JSON)</label>
                                        <textarea value={newStep.config} onChange={e => setNewStep({ ...newStep, config: e.target.value })} rows={2} />
                                    </div>

                                    <div style={{ marginBottom: 8 }}>
                                        <label style={{ fontSize: 12 }}>Input Schema (JSON)</label>
                                        <textarea value={newStep.input_schema} onChange={e => setNewStep({ ...newStep, input_schema: e.target.value })} rows={2} />
                                    </div>

                                    <div style={{ marginBottom: 8 }}>
                                        <label style={{ fontSize: 12 }}>Output Schema (JSON)</label>
                                        <textarea value={newStep.output_schema} onChange={e => setNewStep({ ...newStep, output_schema: e.target.value })} rows={2} />
                                    </div>

                                    <div className="flex-gap">
                                        <button type="submit" className="primary">Save Step</button>
                                        <button type="button" onClick={() => setShowAddStep(false)}>Cancel</button>
                                    </div>
                                </form>
                            )}
                        </div>
                    )}
                </div>

                {/* Right Column: Execution & Runs */}
                <div>
                    <div className="panel">
                        <div className="flex-between" style={{ marginBottom: '1rem' }}>
                            <h3 style={{ margin: 0 }}>Execution History</h3>
                            {activeVersion?.is_published && !workflow.archived && (
                                <button className="primary flex-gap" onClick={handleExecute}>
                                    <Play size={16} /> Execute Run
                                </button>
                            )}
                        </div>

                        {runs.length === 0 ? (
                            <div style={{ color: 'var(--text-secondary)', textAlign: 'center', padding: '1rem 0' }}>
                                No runs for this version yet.
                            </div>
                        ) : (
                            runs.map(run => (
                                <div
                                    key={run.id}
                                    className="list-item flex-between"
                                    style={{ borderColor: activeRunId === run.id ? 'var(--accent)' : '' }}
                                    onClick={() => loadRunDetails(run.id)}
                                >
                                    <div className="flex-gap">
                                        <StateIcon state={run.state} />
                                        Run #{run.id}
                                    </div>
                                    <div className={`badge ${run.state.toLowerCase()}`}>{run.state}</div>
                                </div>
                            ))
                        )}
                    </div>

                    {/* Active Run Details */}
                    {activeRunId && (
                        <div className="panel">
                            <h3 style={{ marginTop: 0 }}>Run #{activeRunId} Details</h3>

                            {runs.find(r => r.id === activeRunId)?.state === 'FAILED' && stepRuns.filter(sr => sr.state === 'FAILED').map(sr => (
                                <div key={`err-${sr.id}`} className="error-banner">
                                    <strong>Step {steps.find(s => s.id === sr.step_id)?.step_order} Failed:</strong><br />
                                    {sr.error_message}
                                </div>
                            ))}

                            <div style={{ marginBottom: '1rem' }}>
                                <strong>Final Output:</strong>
                                <pre>{JSON.stringify(runs.find(r => r.id === activeRunId)?.output_payload, null, 2)}</pre>
                            </div>

                            <h4>Step Execution Trace</h4>
                            {stepRuns.map((sr, idx) => {
                                const step = steps.find(s => s.id === sr.step_id);
                                return (
                                    <div key={sr.id} className="step-card">
                                        <div className="flex-between" style={{ marginBottom: 8 }}>
                                            <div className="flex-gap">
                                                <StateIcon state={sr.state} />
                                                <strong>Step {step?.step_order} ({step?.step_type})</strong>
                                            </div>
                                            <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                                                {sr.completed_at ? new Date(sr.completed_at).toLocaleTimeString() : ''}
                                            </div>
                                        </div>
                                        {sr.error_message && (
                                            <div style={{ color: 'var(--danger)', fontSize: 13, marginTop: 4 }}>
                                                Error: {sr.error_message}
                                            </div>
                                        )}
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
