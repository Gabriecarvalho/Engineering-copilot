export type Project = {
  id: string;
  name: string;
  code: string;
  description: string | null;
  area: string | null;
  created_at: string;
  updated_at: string;
};

export type ProcessingStatus = "PENDING" | "PROCESSING" | "COMPLETED" | "FAILED";

export type DocumentRevision = {
  id: string;
  revision_number: string;
  original_filename: string;
  file_hash: string;
  mime_type: string;
  processing_status: ProcessingStatus;
  processing_error: string | null;
  indexing_status: ProcessingStatus;
  indexing_error: string | null;
  page_count: number;
  created_at: string;
};

export type Document = {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  document_type: string;
  is_deleted: boolean;
  created_at: string;
  updated_at: string;
  revisions: DocumentRevision[];
};

export type Citation = {
  citation: string;
  chunk_id: string;
  document_id: string;
  document_name: string;
  revision_id: string;
  revision_number: string;
  page_number: number;
  content: string;
  relevance_score: number;
};

export type ConversationSummary = {
  id: string;
  project_id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

export type ConversationMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
  sources: Citation[];
};

export type Conversation = ConversationSummary & {
  messages: ConversationMessage[];
};

export type RevisionChange = {
  change_id: string;
  change_type: "ADDED" | "REMOVED" | "MODIFIED";
  category:
    | "REQUIREMENT"
    | "SPECIFICATION"
    | "NUMERIC_VALUE"
    | "DEADLINE"
    | "RESPONSIBILITY"
    | "OTHER";
  old_text: string;
  new_text: string;
  summary: string;
  old_pages: number[];
  new_pages: number[];
};

export type RevisionComparison = {
  document_id: string;
  document_name: string;
  old_revision_id: string;
  old_revision_number: string;
  new_revision_id: string;
  new_revision_number: string;
  summary: string;
  changes: RevisionChange[];
};
