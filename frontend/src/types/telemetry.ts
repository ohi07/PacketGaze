export type EventRow = {
  flow: { label: string | null } & Record<string, number | string | null>;
  score: number;
  flagged: boolean;
  top: Record<string, number>;
};
export type Batch = {
  model: string;
  timestamp: number;
  source: string;
  fps: number;
  p95: number;
  threshold: number;
  events: EventRow[];
};
