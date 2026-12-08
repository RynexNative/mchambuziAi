# ADR 0009: Thesis library categories and document purpose

- **Status:** accepted
- **Date:** 2026-12-08
- **Code:**
  - `backend/app/models/library_category.py`, `backend/app/models/document.py` (`purpose`, `category_id`)
  - `backend/app/api/repository.py`: category and library endpoints
  - `backend/app/schemas/library.py`
  - `backend/alembic/versions/0007_document_purpose.py`, `0008_library_categories.py`
  - `frontend/src/features/admin/repository-page.tsx`, `frontend/src/features/library/`

## Context

The UI calls the comparison corpus the **Thesis library** (*Maktaba ya tasnifu*); code and API keep
the name `repository`. We ran into two problems with it.

1. Past theses uploaded straight into the library also showed up in the admin's list of checks,
   their dashboard and their usage statistics. A library thesis is a source to compare against.
   It is not work that someone is checking.
2. An institution's library grows to hundreds of theses. A flat list is hard to browse. Real
   libraries arrange their shelves by faculty, department or field.

## Decisions

1. **A document has a fixed `purpose`: `check` or `library`.** The purpose is set at upload and
   never changes.
   - Lists of checks, the dashboard and the statistics only include `check` documents.
   - A `check` can still be added to the library. It stays a check (`in_repository = true`).
   - Removing a `check` from the library keeps the document. Removing a `library` upload deletes
     it, because nothing else refers to it.
   - Migration 0007 marks as `library` the documents that are in the library and have no
     `document_uploaded` event. Documents already removed from the library stay `check`, so the
     migration hides nothing.

2. **Every library document belongs to exactly one category.**
   - The `library_categories` table has one level per institution (no nesting). Names are unique
     per institution, ignoring case.
   - A database CHECK makes `category_id` set exactly while `in_repository` is true.
   - Uploading or adding a document to the library without a category is refused. When the
     institution has no categories yet, the API answers 409 `Create a library category first.`
   - The UI enforces the same rule. An admin with no categories sees only a "create your first
     category" form on the Library page. The add-to-library dialog points them there.

3. **Categories organise the library; by default they do not limit detection.** Every submission
   is compared with the whole library of the institution unless the reviewer narrows an analysis
   to some categories. ADR 0010 adds that option and the warning it requires, because narrowing
   hides copying across faculties.

4. **A category is deleted only when it is empty** (409 otherwise). This way no thesis is lost by
   accident. To delete a category, first move its theses to another category.

5. **Every change is audited.** The new activity actions are:
   - `category_created`, `category_updated`, `category_deleted`
   - `repository_moved`

6. **Migration 0008 keeps existing data valid.**
   - It fills a missing `institution_id` from the uploader.
   - It creates one "General" category for each institution that already has library documents,
     and puts those documents in it.
   - It removes from the library any document that still has no institution, so the CHECK holds.

## Consequences

- An admin must make one extra choice per upload (the category). The upload dialog preselects
  the category that is open on the Library page.
- The category list shows document counts and filters the table (`?category_id=`).
- Categories belong to an institution, so the planned `REPOSITORY_SCOPE=all` cannot share them
  across institutions. They would need a mapping first.
