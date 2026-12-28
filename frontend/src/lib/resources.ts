import { tStatus } from "@/lib/i18n";
import definitions from "@/lib/resources.json";

export type Kind = "text" | "long" | "email" | "day" | "time" | "int" | "bool" | "tags" | "map" | "days";

export interface FieldDef {
  name: string;
  label: string;
  kind: Kind;
  required: boolean;
  listed: boolean;
  write: boolean;
  edit: boolean;
  ref?: string;
  options?: string[];
  help?: string;
  default?: string | number | boolean;
  within?: string;
  secret?: boolean;
  min?: number;
  max?: number;
}

export interface ActionDef {
  name: string;
  label: string;
  letter: string;
  states: string[] | null;
  help: string;
  params: FieldDef[];
}

export interface ResourceDef {
  module: string;
  title: string;
  purpose: string;
  ui: string;
  states: string[];
  creatable: boolean;
  patch: boolean;
  editable: string[] | null;
  initial: string;
  order: string;
  fields: FieldDef[];
  actions: ActionDef[];
}

/** One record as the server sends it: its own fields, `<field>_label` for references, `extra` in the detail view. */
export interface Row {
  id: string;
  label: string;
  state: string | null;
  row_version: number;
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  decided_by?: string | null;
  decided_at?: string | null;
  extra?: Record<string, unknown>;
  outcome?: Record<string, unknown> & { private?: Record<string, string> };
  [field: string]: unknown;
}

/** Made by `python -m app.export_resources` from backend/app/resources. Do not edit the JSON file by hand. */
export const RESOURCES = definitions as unknown as Record<string, ResourceDef>;

const CODES = new Set(Object.values(RESOURCES).flatMap((d) => d.fields.flatMap((f) => f.options ?? [])));

/** The name of a record, with its codes (such as CORRECTION) in the language of the reader. */
export const shownLabel = (label: string) => label.split(" · ").map((part) => (CODES.has(part) ? tStatus(part) : part)).join(" · ");
