# Shared-task corpus browser

A static HTML/CSS/JavaScript view of `../data/final/`. No build step, dependencies,
API keys, or backend are required. It reads the existing files without modifying them.

## Open locally

1. Open [index.html](index.html) in a current desktop browser (Chrome, Edge, Firefox,
   or Safari).
2. Click **Choose final folder** and select `corpus-creation/data/final` — the folder
   containing `shared_tasks.jsonl`, not its parent.
3. If the browser asks to let the page read the selected files, allow it. Files are
   read on your computer; the page does not upload them.

Metadata is read first. PDF, text, and image contents are read only when requested.
Folder selection can take a little time for the full corpus. Select the folder again
after changing the data. File access is not retained when the page is closed or reloaded.

## Serve locally

For automatic loading, serve the **corpus-creation directory**, keeping `viewer/`
and `data/final/` beside one another. For example, from `corpus-creation`:

```sh
python3 -m http.server 8776 --bind 127.0.0.1
```

Open <http://127.0.0.1:8776/viewer/>. Refresh to read updated metadata.
Any static HTTP server with directory listings works. Binding to `127.0.0.1` makes
this a local preview. Stop it with Ctrl+C.

If your server does not expose directory listings, metadata, text, and PDFs still
work, but the figure/table gallery cannot enumerate filenames. Use **Choose final
folder** for galleries in that case. A later hosted version can replace enumeration
with an asset index; the viewer currently needs no generated index.

## What you can browse

- The initial **corpus overview** shows totals, collection and research-field
  breakdowns, a year chart, and a task table. All filters sit above the overview;
  totals and charts update to describe the current selection. Click a chart bar
  to filter by its collection, field, or year.
- Open a task from the table to enter its **detail page**, with the overview,
  participant papers, and asset reader. **Back to corpus overview** and the browser's
  Back button return to the same filters and table position.
- Search task IDs/names, paper titles, authors, and teams. Matching ignores accents
  and case; all entered words must match somewhere in the task's metadata.
- Filter by collection, research field, inclusive year range, and recorded participant
  code links. This is metadata search, not full-text search across every PDF.
- Sort by year, task name, participant count, or paper/team ratio.
- Choose an organizer overview or participant paper, then view its metadata, extracted
  Markdown as plain text, PDF, figures, or tables. Click an asset to open it at full size.
- Inspect the full task metadata and follow source/code links.

Totals are calculated from `shared_tasks.jsonl`; they include overview assets. A
collection is the record's `parent_venue` (falling back to `venue`), so workshops
are counted individually. Reported counts and extraction counts are shown as recorded.
Unknown participation counts stay unknown, and the paper/team ratio can exceed one.
Recorded links may be unavailable or refer to third-party repositories.

All document and asset paths must belong to `data/final/`. Intermediate pipeline
files are not needed. PDF embedding depends on the browser; **Open PDF in a new tab**
is available in the PDF view. Organizer overviews are clearly labelled as target papers.

Overview and detail pages use hash navigation (`#overview` and `#task=...`) inside
the same document. This lets the locally selected folder stay available while you
move between pages. Task URLs can be bookmarked when served over HTTP; opening a
task URL directly loads it from the corpus. When opening the HTML as a local file,
select the folder again after a reload.

## Checks

Open [tests.html](tests.html) for the dependency-free parser, search, filter, and
safe-link/path checks. When served over HTTP with the corpus available, the page
also runs an integration check for initial loading, empty search results, and reset.
It also checks that tasks open on a separate detail page and that Back preserves
the overview filters.
The title and results identify failures.

The viewer code lives outside the ignored data directory and can be committed.
The corpus keeps its existing Git ignore rules. To share the browser without data,
copy the entire `viewer/` directory, then select a local final folder.
