export type Pair = [number, number];

export type TableData = {
  row_labels: string[];
  col_labels: string[];
  values: (number | null)[][];
  row_totals: number[];
  col_totals: number[];
  grand_total: number;
};

export type ConfigData = {
  required_width: number;
  threshold: number;
  primary: Pair[];
  complementary: Pair[];
  primary_at_most_threshold: boolean;
  primary_at_least_one: boolean;
};

export type Payload = { table: TableData; config: ConfigData };
export type Issue = { row: number | null; col: number | null; message: string };
export type Status = 'exact' | 'narrow' | 'no_disclosure' | 'unverified';

export type Proof = { bound: number; multipliers: [string, number, string][]; witness: number };

export type Explanation = {
  value: number;
  arithmetic: string;
  terms: {
    kind: 'row' | 'col';
    index: number;
    coefficient: string;
    total: number;
    published: number;
    hidden_sum: number;
  }[];
  adjustments: { cell: Pair; coefficient: string; limit: number; contribution: string }[];
};

export type Move = { cell: Pair; delta: number };

export type Finding = {
  cell: Pair;
  status: Status;
  sensitive: boolean;
  known_small: boolean;
  bridge: boolean;
  cycle: Move[] | null;
  lower: Proof | null;
  upper: Proof | null;
  lower_explanation: Explanation | null;
  upper_explanation: Explanation | null;
};

export type AuditEvent =
  | { type: 'start'; cells: Pair[] }
  | { type: 'finding'; finding: Finding & { new_witnesses: number[][] } }
  | { type: 'done'; complete: boolean }
  | { type: 'error'; code: string; message: string };

export type RepairPlan = {
  added: Pair[];
  steps: { target: Pair; added: Pair[]; cycle: Move[] }[];
  before: { cell: Pair; lower: number; upper: number }[];
  after: { cell: Pair; lower: number; upper: number }[];
  unresolved: { cell: Pair; reason: 'unprotectable' | 'unverified' }[];
};

export type Health = { demo: boolean; limits: { max_side: number; max_bytes: number } };
export type Sample = { id: string; name: string; description: string; mode: 'prepare' | 'check'; csv: string };
export type Validation = { issues: Issue[]; hidden: Pair[]; sensitive: Pair[]; small_cells: Pair[] };
