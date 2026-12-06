/** details_json of an audit record shown as compact JSON (FR-15.2). */
export function AuditDetails({ details }) {
  return <code className="break-all font-mono text-xs">{JSON.stringify(details)}</code>;
}
