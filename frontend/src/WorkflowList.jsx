import { useState, useEffect } from 'react';
import { api } from './api';
import { Plus, Archive } from 'lucide-react';

export default function WorkflowList({ onSelect }) {
    const [workflows, setWorkflows] = useState([]);
    const [loading, setLoading] = useState(true);
    const [showCreate, setShowCreate] = useState(false);
    const [name, setName] = useState('');
    const [desc, setDesc] = useState('');

    const loadWorkflows = async () => {
        try {
            const data = await api.getWorkflows();
            setWorkflows(data);
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        loadWorkflows();
    }, []);

    const handleCreate = async (e) => {
        e.preventDefault();
        if (!name.trim()) return;
        try {
            await api.createWorkflow(name, desc);
            setName('');
            setDesc('');
            setShowCreate(false);
            loadWorkflows();
        } catch (e) {
            alert(e.message);
        }
    };

    if (loading) return <div>Loading workflows...</div>;

    return (
        <div>
            <div className="flex-between" style={{ marginBottom: '1.5rem' }}>
                <h2>Workflows</h2>
                <button className="primary flex-gap" onClick={() => setShowCreate(!showCreate)}>
                    <Plus size={16} /> New Workflow
                </button>
            </div>

            {showCreate && (
                <form className="panel" onSubmit={handleCreate}>
                    <div style={{ marginBottom: 12 }}>
                        <label style={{ display: 'block', marginBottom: 4 }}>Name</label>
                        <input value={name} onChange={e => setName(e.target.value)} autoFocus />
                    </div>
                    <div style={{ marginBottom: 12 }}>
                        <label style={{ display: 'block', marginBottom: 4 }}>Description</label>
                        <input value={desc} onChange={e => setDesc(e.target.value)} />
                    </div>
                    <div className="flex-gap">
                        <button type="submit" className="primary">Create</button>
                        <button type="button" onClick={() => setShowCreate(false)}>Cancel</button>
                    </div>
                </form>
            )}

            {workflows.map(wf => (
                <div key={wf.id} className="list-item flex-between" onClick={() => onSelect(wf.id)}>
                    <div>
                        <div className="flex-gap" style={{ marginBottom: 4 }}>
                            <strong>{wf.name}</strong>
                            {wf.archived && <span className="badge"><Archive size={12} style={{ marginRight: 4 }} />Archived</span>}
                        </div>
                        <div style={{ color: 'var(--text-secondary)', fontSize: 14 }}>{wf.description || 'No description'}</div>
                    </div>
                    <div style={{ color: 'var(--text-secondary)', fontSize: 12 }}>
                        Created {new Date(wf.created_at).toLocaleDateString()}
                    </div>
                </div>
            ))}

            {workflows.length === 0 && !showCreate && (
                <div className="panel" style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>
                    No workflows found. Create one to get started.
                </div>
            )}
        </div>
    );
}
