import { useState } from "react";
import { Link } from "react-router-dom";
import { PrototypeShell } from "../components/PrototypeShell";
import { BackendStatus } from "../components/BackendStatus";

export function SystemPage() {
  const [check, setCheck] = useState(0);
  return (
    <PrototypeShell>
      <main className="workspace reading-page">
        <div className="page-heading">
          <h1>System status</h1>
          <button className="button" onClick={() => setCheck(c => c + 1)}>Check again</button>
        </div>
        <BackendStatus key={check} />
        <div className="system-help">
          <p>This demonstration is for sample records. The project is designed for future patient-document review, subject to approval, privacy safeguards, and clinical validation.</p>
          <Link className="text-link" to="/experiments">Evaluation results</Link>
          <details>
            <summary>How to review a record</summary>
            <ol>
              <li>Create a record and upload its source documents.</li>
              <li>Review the extracted text against the originals, especially dates and numbers.</li>
              <li>Generate a summary. Select a citation, then choose <strong>Open source page</strong> to verify it.</li>
              <li>Export the reviewed summary as text or JSON.</li>
            </ol>
          </details>
        </div>
      </main>
    </PrototypeShell>
  );
}
