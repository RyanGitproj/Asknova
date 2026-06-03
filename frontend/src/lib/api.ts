import axios from 'axios';
import type {
  Dataset,
  DatasetDetail,
  DatasetList,
  Conversation,
  Message,
  QueryRequest,
  QueryResponse,
  LLMProvider,
} from '@/types';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 30000,
});



apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isAxiosError(error)) {
      const message =
        error.response?.data?.detail ||
        error.response?.data?.message ||
        error.message ||
        'An unexpected error occurred';
      const status = error.response?.status || 500;
      return Promise.reject(new Error(`[${status}] ${message}`));
    }
    return Promise.reject(new Error('An unexpected error occurred'));
  }
);

// ── Dataset APIs ──────────────────────────────────────────────────────

async function uploadFile(file: File): Promise<Dataset> {
  const formData = new FormData();
  formData.append('file', file);
  const { data } = await apiClient.post<Dataset>('/api/datasets/', formData, {
    timeout: 120000,
  });
  return data;
}

async function listDatasets(skip = 0, limit = 50): Promise<DatasetList> {
  const { data } = await apiClient.get<DatasetList>('/api/datasets/', {
    params: { skip, limit },
  });
  return data;
}

async function getDataset(id: string): Promise<DatasetDetail> {
  const { data } = await apiClient.get<DatasetDetail>(`/api/datasets/${id}`);
  return data;
}

async function deleteDataset(id: string): Promise<void> {
  await apiClient.delete(`/api/datasets/${id}`);
}

// ── Conversation APIs ─────────────────────────────────────────────────

async function listConversations(datasetId: string): Promise<Conversation[]> {
  const { data } = await apiClient.get<Conversation[]>(
    `/api/datasets/${datasetId}/conversations`
  );
  return data;
}

async function getMessages(conversationId: string): Promise<Message[]> {
  const { data } = await apiClient.get<Message[]>(
    `/api/conversations/${conversationId}/messages`
  );
  return data;
}

async function deleteConversation(conversationId: string): Promise<void> {
  await apiClient.delete(`/api/conversations/${conversationId}`);
}

// ── Query APIs ────────────────────────────────────────────────────────

async function askDataset(
  datasetId: string,
  request: QueryRequest
): Promise<QueryResponse> {
  const { data } = await apiClient.post<QueryResponse>(
    `/api/datasets/${datasetId}/ask`,
    request
  );
  return data;
}

async function askDatasetStream(
  datasetId: string,
  request: QueryRequest,
  onToken: (token: string) => void
): Promise<QueryResponse> {
  const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
  const url = `${baseURL}/api/datasets/${datasetId}/ask/stream`;

  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const errorBody = await response.json();
      detail = errorBody.detail || errorBody.message || detail;
    } catch {
      // ignore JSON parse errors for non-JSON error responses
    }
    throw new Error(`[${response.status}] ${detail}`);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error('Response body is not readable');
  }

  const decoder = new TextDecoder();
  let buffer = '';
  let finalResponse: QueryResponse | null = null;

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');

      // Keep the last incomplete line in the buffer
      buffer = lines.pop() ?? '';

      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed) continue;

        if (trimmed.startsWith('data: ')) {
          const jsonStr = trimmed.slice(6); // strip 'data: '
          if (jsonStr.trim() === '[DONE]') continue;

          try {
            const event = JSON.parse(jsonStr);
            if (event.type === 'token' && typeof event.content === 'string') {
              onToken(event.content);
            } else if (event.type === 'done') {
              finalResponse = {
                answer: event.answer ?? '',
                sql_query: event.sql_query,
                result_table: event.result_table,
                source_passages: event.source_passages,
                conversation_id: event.conversation_id ?? '',
              };
            } else if (event.type === 'error') {
              throw new Error(event.message || 'Stream error from server');
            }
          } catch (parseError) {
            // If it's our own thrown error, re-throw it
            if (parseError instanceof Error && parseError.message !== 'Unexpected token') {
              // Check if it's a JSON parse error or our custom error
              if (!(parseError instanceof SyntaxError)) {
                throw parseError;
              }
            }
            // Ignore malformed JSON lines – the server may send keep-alive comments
          }
        }
        // Lines starting with `:` are SSE comments (keep-alive), ignore them
      }
    }
  } catch (error) {
    // If the reader fails mid-stream, we may still have a partial response
    if (!finalResponse && error instanceof Error) {
      throw error;
    }
  } finally {
    reader.releaseLock();
  }

  if (!finalResponse) {
    throw new Error('Stream ended without a complete response');
  }

  return finalResponse;
}

async function freeChat(
  question: string,
  provider?: string
): Promise<{ answer: string; llm_provider: string }> {
  const { data } = await apiClient.post<{ answer: string; llm_provider: string }>('/api/ask/free', {
    question,
    llm_provider: provider,
  });
  return data;
}

// ── LLM APIs ─────────────────────────────────────────────────────────

async function getProviders(): Promise<LLMProvider[]> {
  const { data } = await apiClient.get<LLMProvider[]>('/api/llm/providers');
  return data;
}

async function getKeys(): Promise<{
  groq_api_key_set: boolean;
  gemini_api_key_set: boolean;
  ollama_base_url: string;
  llm_provider: string;
  groq_model: string;
  gemini_model: string;
  ollama_model: string;
}> {
  const { data } = await apiClient.get('/api/llm/keys');
  return data;
}

async function updateKeys(payload: {
  groq_api_key?: string;
  gemini_api_key?: string;
  ollama_base_url?: string;
  llm_provider?: string;
}): Promise<void> {
  await apiClient.post('/api/llm/keys', payload);
}

export const api = {
  datasets: {
    uploadFile,
    listDatasets,
    getDataset,
    deleteDataset,
  },
  conversations: {
    listConversations,
    getMessages,
    deleteConversation,
  },
  query: {
    askDataset,
    askDatasetStream,
    freeChat,
  },
  llm: {
    getProviders,
    getKeys,
    updateKeys,
  },
};

export default api;
