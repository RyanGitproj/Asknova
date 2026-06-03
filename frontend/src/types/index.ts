export type FileType = 'csv' | 'xlsx' | 'pdf';

export type MessageRole = 'user' | 'assistant';

export interface Dataset {
  id: string;
  name: string;
  file_type: FileType;
  file_path: string;
  row_count: number | null;
  page_count: number | null;
  schema_info: string | null;
  created_at: string;
  updated_at: string;
}

export interface DatasetDetail extends Dataset {
  conversations: Conversation[];
}

export interface Conversation {
  id: string;
  dataset_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
}

export interface QueryRequest {
  question: string;
  conversation_id?: string;
  llm_provider?: string;
}

export interface SourcePassage {
  text: string;
  page: number;
  score: number;
}

export interface QueryResponse {
  answer: string;
  sql_query?: string;
  result_table?: Record<string, unknown>[];
  source_passages?: SourcePassage[];
  conversation_id: string;
}

export interface LLMProvider {
  name: string;
  model: string;
  available: boolean;
}

export interface DatasetList {
  datasets: Dataset[];
  total: number;
}

export interface ApiError {
  detail: string;
  status_code: number;
}
