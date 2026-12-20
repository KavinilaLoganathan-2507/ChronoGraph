import { apiClient } from './api';
import type {
  DeleteDocumentResponse,
  DocumentListResponse,
  DocumentRecord,
  DocumentUploadResponse,
  ProcessDocumentResponse,
} from '../types/document';

export async function listDocuments(): Promise<DocumentListResponse> {
  const response = await apiClient.get<DocumentListResponse>('/documents');
  return response.data;
}

export async function getDocumentDetail(documentId: string): Promise<DocumentRecord> {
  const response = await apiClient.get<DocumentRecord>(`/documents/${documentId}`);
  return response.data;
}

export async function uploadDocument(
  file: File,
  sourceSystem = 'manual_upload',
  onProgress?: (percent: number) => void,
): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('source_system', sourceSystem);

  const response = await apiClient.post<DocumentUploadResponse>(
    '/documents/upload',
    formData,
    {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    },
  );
  return response.data;
}

export async function processDocument(
  documentId: string,
  useLlm = false,
): Promise<ProcessDocumentResponse> {
  const response = await apiClient.post<ProcessDocumentResponse>(
    `/documents/${documentId}/process`,
    { use_llm: useLlm },
  );
  return response.data;
}

export async function deleteDocument(
  documentId: string,
): Promise<DeleteDocumentResponse> {
  const response = await apiClient.delete<DeleteDocumentResponse>(
    `/documents/${documentId}`,
  );
  return response.data;
}
