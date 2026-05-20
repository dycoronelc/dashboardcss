import { apiRequest, buildQuery } from "./client";

export type AuditEvent = {
  event_id: string;
  event_type: string;
  user_id: string | null;
  ip_address: string | null;
  user_agent: string | null;
  resource_type: string | null;
  resource_id: string | null;
  details: Record<string, unknown>;
  created_at: string;
};

export type AuditEventListResponse = {
  items: AuditEvent[];
  total: number;
};

export function fetchAuditEvents(params?: {
  limit?: number;
  offset?: number;
  event_type?: string;
}): Promise<AuditEventListResponse> {
  return apiRequest(
    `/api/v1/audit/events${buildQuery({
      limit: params?.limit,
      offset: params?.offset,
      event_type: params?.event_type,
    })}`,
  );
}
