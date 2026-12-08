import { FileUp } from "lucide-react";
import { useRef, useState, type DragEvent, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import { errorText } from "../../api/error-text";
import { Alert } from "../../components/feedback/states";
import { SelectField, TextField } from "../../components/form/fields";
import { Button } from "../../components/ui/button";
import { Dialog } from "../../components/ui/dialog";
import { useMessages } from "../../i18n/use-language";
import { cn } from "../../lib/cn";
import { config } from "../../lib/config";
import { fill, formatBytes } from "../../lib/format";
import type { Document } from "../../types/contracts";
import type { LibraryCategory } from "../../types/library";
import {
  ACCEPT_ATTRIBUTE,
  fileProblem,
  MAX_TITLE_LENGTH,
  titleFromFilename,
  type FileProblem,
} from "./upload-rules";

type Upload = (
  form: FormData,
  onProgress: (fraction: number) => void,
  signal: AbortSignal,
) => Promise<Document>;

/**
 * Pick or drop a PDF/DOCX, give it a title, and upload it with a progress bar.
 * Used for both ordinary uploads and thesis-library uploads (`forRepository`), which also
 * need a category from `categories` (preselected: `defaultCategory`).
 */
export function UploadDialog({
  upload,
  forRepository = false,
  categories = [],
  defaultCategory,
  onUploaded,
  onClose,
}: {
  upload: Upload;
  forRepository?: boolean;
  categories?: LibraryCategory[];
  defaultCategory?: string | null;
  onUploaded: (document: Document) => void;
  onClose: () => void;
}) {
  const messages = useMessages().app;
  const text = messages.upload;
  const inputRef = useRef<HTMLInputElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState(
    defaultCategory ?? (categories.length === 1 ? categories[0].id : ""),
  );
  const needsCategory = forRepository && !category;
  const [dragging, setDragging] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const problemText = (problem: FileProblem) =>
    problem === "tooLarge" ? fill(text.tooLarge, { mb: config.maxUploadMb }) : text[problem];

  const choose = (picked: File | undefined) => {
    if (!picked) return;
    const problem = fileProblem(picked, config.maxUploadMb);
    setError(problem ? problemText(problem) : null);
    setFile(problem ? null : picked);
    if (!problem && !title) setTitle(titleFromFilename(picked.name));
  };

  const onDrop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    choose(event.dataTransfer.files[0]);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!file || needsCategory) return;
    const form = new FormData();
    form.append("file", file);
    if (forRepository) form.append("category_id", category);
    if (title.trim()) form.append("title", title.trim());
    const controller = new AbortController();
    abortRef.current = controller;
    setError(null);
    setProgress(0);
    try {
      onUploaded(await upload(form, setProgress, controller.signal));
    } catch (caught) {
      if (caught instanceof DOMException && caught.name === "AbortError") return;
      setProgress(null);
      setError(
        caught instanceof ApiError && caught.status === 413
          ? fill(text.tooLarge, { mb: config.maxUploadMb })
          : errorText(caught, messages.states),
      );
    }
  };

  const close = () => {
    abortRef.current?.abort();
    onClose();
  };

  const uploading = progress !== null;
  return (
    <Dialog
      title={forRepository ? text.repositoryTitle : text.title}
      onClose={close}
      wide
      footer={
        <>
          <Button variant="outline" onClick={close}>
            {messages.actions.cancel}
          </Button>
          <Button
            type="submit"
            form="upload-form"
            busy={uploading}
            disabled={!file || needsCategory}
          >
            {uploading
              ? fill(text.uploading, { percent: Math.round(progress * 100) })
              : text.submit}
          </Button>
        </>
      }
    >
      <form id="upload-form" onSubmit={submit} className="flex flex-col gap-4">
        {forRepository && (
          <SelectField
            label={messages.library.chooseCategory}
            hint={messages.library.chooseCategoryHint}
            value={category}
            onChange={(event) => setCategory(event.target.value)}
            required
          >
            <option value="" disabled>
              —
            </option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </SelectField>
        )}
        <div
          onDragOver={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={cn(
            "flex flex-col items-center gap-2 rounded-2xl border-2 border-dashed px-6 py-8 text-center transition-colors",
            dragging ? "border-brand-500 bg-tint" : "border-line bg-canvas",
          )}
        >
          <FileUp aria-hidden="true" className="size-7 text-brand-600" />
          {file ? (
            <p className="text-sm font-medium text-ink-950">
              {file.name}{" "}
              <span className="font-normal text-ink-400">({formatBytes(file.size)})</span>
            </p>
          ) : (
            <p className="text-sm text-ink-600">
              {text.drop}{" "}
              <button
                type="button"
                onClick={() => inputRef.current?.click()}
                className="font-semibold text-brand-600 underline-offset-2 hover:underline"
              >
                {text.browse}
              </button>
            </p>
          )}
          {file && !uploading && (
            <button
              type="button"
              onClick={() => inputRef.current?.click()}
              className="text-xs font-semibold text-brand-600 hover:underline"
            >
              {text.browse}
            </button>
          )}
          <p className="text-xs text-ink-400">{fill(text.limits, { mb: config.maxUploadMb })}</p>
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPT_ATTRIBUTE}
            className="sr-only"
            tabIndex={-1}
            onChange={(event) => choose(event.target.files?.[0])}
          />
        </div>

        {uploading && (
          <div
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(progress * 100)}
            className="h-1.5 overflow-hidden rounded-full bg-tint"
          >
            <div
              className="h-full rounded-full bg-brand-600 transition-[width]"
              style={{ width: `${Math.round(progress * 100)}%` }}
            />
          </div>
        )}

        <TextField
          label={text.docTitle}
          hint={text.docTitleHint}
          value={title}
          maxLength={MAX_TITLE_LENGTH}
          onChange={(event) => setTitle(event.target.value)}
          disabled={uploading}
        />

        {error && <Alert tone="error">{error}</Alert>}

        <Alert tone={forRepository ? "warning" : "info"}>
          {forRepository ? text.repositoryNote : text.privacy}
        </Alert>
      </form>
    </Dialog>
  );
}
