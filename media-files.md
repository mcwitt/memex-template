# Media files

Workflow for non-textual captures (photos, sketches, voice memos, PDFs) that the user owns and would otherwise be lost. Media with a stable public URL should be linked directly rather than copied locally.

- **Layout.** Place media in `notes/media/`, named `YYYY-MM-DD-short-description.ext` to mirror the source-note convention. Reference it from source notes with relative markdown links — `![whiteboard sketch](media/2026-05-28-arch-sketch.jpg)` for images, `[voice memo](media/2026-05-28-shower-thought.m4a)` for everything else.

- **Git.** `notes/media/` is excluded from version control. The prose in `notes/` remains the source of truth; media is treated as recoverable from cloud backup.

- **Cloud sync.** Mirror `notes/media/` to a user-configured remote (Google Drive, S3, etc.) via `rclone`:
  ```sh
  rclone sync notes/media/ gdrive:memex-media/     # push after capture
  rclone sync gdrive:memex-media/ notes/media/     # pull on a fresh checkout
  ```
  If the user has not configured a remote when media first appears, prompt them to set one up — orphaned local files will be lost on the next clone.

- **Capture flow.** Save the file to `notes/media/`, create or update the source note that references it, then push to the remote (or remind the user to).
