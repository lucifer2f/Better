import { useState } from 'react';
import WorkflowList from './WorkflowList';
import WorkflowDetail from './WorkflowDetail';
import { Settings } from 'lucide-react';

function App() {
  const [selectedWorkflowId, setSelectedWorkflowId] = useState(null);

  return (
    <div className="app-container">
      <div className="header">
        <Settings size={28} color="var(--accent)" />
        <div>
          <h1>AI Workflow Orchestrator</h1>
          <div style={{ color: 'var(--text-secondary)', fontSize: 14 }}>Deterministic Execution Engine</div>
        </div>
      </div>

      {selectedWorkflowId ? (
        <WorkflowDetail
          workflowId={selectedWorkflowId}
          onBack={() => setSelectedWorkflowId(null)}
        />
      ) : (
        <WorkflowList onSelect={setSelectedWorkflowId} />
      )}
    </div>
  );
}

export default App;
