export type ComponentState =
  | 'healthy'
  | 'not_configured'
  | 'pending_integration'
  | 'unavailable';

export interface ComponentStatus {
  status: ComponentState;
  detail: string;
}

export interface HealthResponse {
  status: 'ok' | 'degraded';
  service: string;
  title: string;
  version: string;
  environment: string;
  auth_mode: string;
  timestamp_utc: string;
  components: {
    api: ComponentStatus;
    neo4j: ComponentStatus;
    llm_provider: ComponentStatus;
  };
}
