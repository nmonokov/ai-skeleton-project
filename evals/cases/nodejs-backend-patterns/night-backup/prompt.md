We need backups. A button in the admin page will start one with `POST /api/backups`, and the server itself makes one every
night at 3:00 local time.

A backup is everything that `exportLines()` in src/store.js yields, one line each, in one file in the folder `BACKUP_DIR`
(default `backups/`). With our real data that takes several minutes. Keep the last 14 backups and delete older ones.

docs/admin-page.md says what the page asks for and shows. No new dependencies. Please describe the backups in the README.
