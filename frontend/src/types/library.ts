/** Thesis-library categories (backend/app/schemas/library.py, ADR 0009). */
import type { ISODateTime, UUID } from "./contracts";

export interface LibraryCategory {
  id: UUID;
  name: string;
  description: string | null;
  created_at: ISODateTime;
  document_count: number; // documents in the library under this category
}

export interface CategoryInput {
  name: string;
  description?: string | null;
}
