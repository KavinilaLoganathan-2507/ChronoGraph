export interface NavItem {
  path: string;
  label: string;
  description: string;
  iconName:
    | 'dashboard'
    | 'documents'
    | 'processing'
    | 'graph'
    | 'investigations'
    | 'timeline'
    | 'evidence'
    | 'settings';
}

export const NAV_ITEMS: NavItem[] = [
  {
    path: '/',
    label: 'Dashboard',
    description: 'Platform telemetry, subsystem health, and recent forensic activity',
    iconName: 'dashboard',
  },
  {
    path: '/documents',
    label: 'Documents',
    description: 'Enterprise record ingestion, validation, and source registry',
    iconName: 'documents',
  },
  {
    path: '/processing',
    label: 'Data Processing',
    description: 'Extraction pipeline status, temporal normalization, and logs',
    iconName: 'processing',
  },
  {
    path: '/graph',
    label: 'Knowledge Graph',
    description: 'Interactive Neo4j temporal graph explorer',
    iconName: 'graph',
  },
  {
    path: '/investigations',
    label: 'Investigations',
    description: 'Natural-language temporal GraphRAG investigation workspace',
    iconName: 'investigations',
  },
  {
    path: '/timeline',
    label: 'Timeline',
    description: 'Chronological event sequence and state transitions',
    iconName: 'timeline',
  },
  {
    path: '/evidence',
    label: 'Evidence Explorer',
    description: 'Traceable source passages and extracted claim verification',
    iconName: 'evidence',
  },
  {
    path: '/settings',
    label: 'Settings',
    description: 'Runtime environment, Neo4j, and LLM provider configuration',
    iconName: 'settings',
  },
];
