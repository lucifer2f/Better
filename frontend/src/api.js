const API_BASE = 'http://localhost:5000/api';

export const api = {
    // Workflows
    getWorkflows: async () => {
        const res = await fetch(`${API_BASE}/workflows`);
        if (!res.ok) throw new Error('Failed to fetch workflows');
        return res.json();
    },

    createWorkflow: async (name, description) => {
        const res = await fetch(`${API_BASE}/workflows`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, description })
        });
        if (!res.ok) throw new Error('Failed to create workflow');
        return res.json();
    },

    getWorkflow: async (id) => {
        const res = await fetch(`${API_BASE}/workflows/${id}`);
        if (!res.ok) throw new Error('Failed to fetch workflow');
        return res.json();
    },

    archiveWorkflow: async (id) => {
        const res = await fetch(`${API_BASE}/workflows/${id}/archive`, { method: 'POST' });
        if (!res.ok) throw new Error('Failed to archive workflow');
        return res.json();
    },

    // Versions
    getVersions: async (workflowId) => {
        const res = await fetch(`${API_BASE}/workflows/${workflowId}/versions`);
        if (!res.ok) throw new Error('Failed to fetch versions');
        return res.json();
    },

    createVersion: async (workflowId, versionNumber) => {
        const res = await fetch(`${API_BASE}/workflows/${workflowId}/versions`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ version_number: versionNumber })
        });
        if (!res.ok) throw new Error('Failed to create version');
        return res.json();
    },

    publishVersion: async (versionId) => {
        const res = await fetch(`${API_BASE}/versions/${versionId}/publish`, { method: 'POST' });
        if (!res.ok) {
            const data = await res.json();
            throw new Error(data.error || 'Failed to publish version');
        }
        return res.json();
    },

    // Steps
    getSteps: async (versionId) => {
        const res = await fetch(`${API_BASE}/versions/${versionId}/steps`);
        if (!res.ok) throw new Error('Failed to fetch steps');
        return res.json();
    },

    addStep: async (versionId, step) => {
        const res = await fetch(`${API_BASE}/versions/${versionId}/steps`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(step)
        });
        if (!res.ok) {
            const data = await res.json();
            throw new Error(data.error || 'Failed to add step');
        }
        return res.json();
    },

    deleteStep: async (stepId) => {
        const res = await fetch(`${API_BASE}/steps/${stepId}`, { method: 'DELETE' });
        if (!res.ok) throw new Error('Failed to delete step');
        return res.json();
    },

    // Runs
    getRuns: async (versionId) => {
        const res = await fetch(`${API_BASE}/versions/${versionId}/runs`);
        if (!res.ok) throw new Error('Failed to fetch runs');
        return res.json();
    },

    createRun: async (versionId, inputPayload) => {
        const res = await fetch(`${API_BASE}/versions/${versionId}/runs`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ input_payload: inputPayload })
        });
        if (!res.ok) {
            const data = await res.json();
            throw new Error(data.error || 'Failed to create run');
        }
        return res.json();
    },

    executeRun: async (runId) => {
        const res = await fetch(`${API_BASE}/runs/${runId}/execute`, { method: 'POST' });
        if (!res.ok) throw new Error('Failed to execute run');
        return res.json();
    },

    getStepRuns: async (runId) => {
        const res = await fetch(`${API_BASE}/runs/${runId}/steps`);
        if (!res.ok) throw new Error('Failed to fetch step runs');
        return res.json();
    }
};
