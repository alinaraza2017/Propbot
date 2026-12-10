/** Text and tone of each in-app alert type; an alert carries no RFP or task text (SEC-12, FR-17.4). */
export const ALERT_EVENTS = Object.freeze({
  task_assigned: { label: "A task was assigned to you", tone: "blue" },
  task_due_soon: { label: "A task is due soon", tone: "amber" },
  task_overdue: { label: "A task is overdue", tone: "red" },
});
