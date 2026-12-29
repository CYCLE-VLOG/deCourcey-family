# The de Courcey and Alloway Family — The Historical Archive

A static family-history site covering the de Courcey, Alloway, Strasburg, Scott and Heaton families.

Published with GitHub Pages: **https://cycle-vlog.github.io/deCourcey-family/**

- `index.html` — main archive page (tree, stories, films, sources)
- `explorer.html` — interactive explorer & map
- `documents/` — research dossiers
- `assets/` — photos, video films, artifacts

Living relatives (anyone with no recorded death born after 1916, or whose status is unknown) are shown by first name, approved profile photo (or silhouette), and position in the tree only — no surnames, middle/maiden names, dates, ages, places, marriage dates, notes, events, sources, or variants (`first_name_photo`, enforced at build time by `tools/privacy_lock.py`). Under-18 / age-unconfirmed minors remain initial + silhouette until approved.
Suggestions, corrections and photos go through the **Edit** button on any panel.

## Notes for maintainers

This is a published mirror. Panels are identified by opaque refs (`REF-001` … `REF-061`);
the ref → person map is kept locally and is not part of this repository.
On github.io the panel form posts to FormSubmit (free form→email relay, endpoint alias
`aa9e39dc…`, which forwards to John's inbox); text notes go through its JSON endpoint and
notes with photos go through a hidden multipart form to the same endpoint, then land on
`thanks.html`. The local Tailscale copy still posts to `suggest_server.py`.
