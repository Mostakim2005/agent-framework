---
name: topic-manager
description: >-
  Standard operating procedure for managing topic-based folders, clean deliverable archiving,
  and maintaining the master catalog chart in Documents/Antigravity.
  Triggers on requests like "copy necessary files to the anti-gravity folder", "save necessary",
  "copy necessary", "save to antigravity", or when asked to archive, organize, or access deliverables.
  Enforces the Rephrase -> Example Preview -> Confirm protocol before making changes.
---

# Topic & Deliverable Management Skill

This skill enforces persistent, organized, and cataloged file storage in the user's permanent document root across all models and conversations.

## Core Directories
* **Master Topic Root**: `%USERPROFILE%\Documents\Antigravity\`
* **Master Catalog File**: `%USERPROFILE%\Documents\Antigravity\TOPIC_CATALOG.md`

---

## Operating Protocol

### Step 0: Action Protocol (Rephrase & Action Example)
Before modifying, moving, or writing any files:
1. **Rephrase Understanding**: Restate your exact understanding of what the user wants to achieve clearly and concisely.
2. **Show Action Example**: Show a clear example of what will be done (target destination path, table of planned files to copy, mock catalog entry).
3. **Direct Execution**: A separate pre-execution preview gate or confirmation pause is NOT required; proceed with execution directly.

### Step 1: Classify the Topic
1. Inspect `%USERPROFILE%\Documents\Antigravity\TOPIC_CATALOG.md`.
2. Match deliverables to an **existing topic** (e.g. `GazBoard`, `AI-Research-and-Learning`) or create a clean, descriptive new topic folder (e.g., `Documents\Antigravity\<New-Topic-Name>\`).

### Step 2: Filter and Curate Deliverables
* **DO COPY**:
  * Source code & scripts (`.js`, `.py`, `.ts`, `.html`, `.css`, `.sh`, `.ps1`)
  * Data & databases (`.json`, `.csv`, `.db`, `.sqlite`, `.parquet`)
  * Documentation & reports (`.md`, `.pdf`, `.txt`)
  * Schemas & configuration files (`.yaml`, `.sql`, config files)
* **DO NOT COPY**:
  * Internal engine transcripts (`transcript.jsonl`, `transcript_full.jsonl`)
  * Tool step execution logs (`output.txt`, `steps/`, `messages/`)
  * Metadata files (`*.metadata.json`)
  * Temporary runtime locks or caches

### Step 3: Execute the Copy / Move
* Copy curated files into the destination topic folder.
* Ensure relative cross-references between code, styles, and data remain intact.

### Step 4: Update the Master Catalog Chart
Open `%USERPROFILE%\Documents\Antigravity\TOPIC_CATALOG.md` and update it with a structured Markdown chart:
1. Update the topic's file inventory table:
   * **File Name**
   * **File Type**
   * **Role & Description** (What the file does and why it is useful for future sessions)
2. If a new topic was created, register it in Section 2 with its scope and folder path.
3. Update the `Last Updated` timestamp at the top of the file.

### Step 5: Final Report to User
Report back with:
* The target topic directory path.
* A summary table of the saved files.
* Clickable file links to the saved files and `TOPIC_CATALOG.md`.
