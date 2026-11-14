export type CreateCollaboratorTaskInput = {
  command_id: string;
  idempotency_key: string;
  correlation_id: string;
  requirement_id: string;
  task_kind: "REQUIREMENT_CHECK" | "DOCUMENT_PREPARATION" | "SITE_VISIT" | "TECHNICAL_PREPARATION" | "ADMINISTRATIVE_PREPARATION";
  title: string;
  objective: string;
  due_at?: string;
};
