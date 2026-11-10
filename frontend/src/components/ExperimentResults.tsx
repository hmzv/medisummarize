import type { ExperimentRun } from "../api/experiments";

export const PLANNED_MODELS = ["Tesseract", "Pretrained TrOCR-small", "Fine-tuned TrOCR-small"];
export const percent = (value: number) => `${(value * 100).toFixed(1)}%`;

export function ExperimentTable({ runs, planned = true }: { runs: ExperimentRun[]; planned?: boolean }) {
  const pending = planned ? PLANNED_MODELS.filter(model => !runs.some(run => run.model === model)) : [];
  return <div className="table-scroll" tabIndex={0} aria-label="Scrollable experiment results"><table className="results-table"><thead><tr><th scope="col">Model</th><th scope="col">Dataset</th><th scope="col">Status / split</th><th scope="col">CER <span className="metric-direction">↓</span></th><th scope="col">Exact match <span className="metric-direction">↑</span></th></tr></thead><tbody>
    {runs.map(run => <tr key={run.id}><th scope="row">{run.model}<small>{run.samples.toLocaleString()} crops</small></th><td>{run.dataset}</td><td><span className="status-label imported">Imported · {run.split}</span></td><td className="numeric">{percent(run.metrics.cer)}</td><td className="numeric">{percent(run.metrics.exact_match)}</td></tr>)}
    {pending.map(model => <tr key={model}><th scope="row">{model}</th><td>RxHandBD v3</td><td><span className="status-label neutral">Not run</span></td><td className="numeric">—</td><td className="numeric">—</td></tr>)}
    {!runs.length && !pending.length && <tr><td colSpan={5}>No results match this filter. Choose another split or model.</td></tr>}
  </tbody></table></div>;
}
