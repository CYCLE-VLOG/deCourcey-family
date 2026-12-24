# The de Courcey and Alloway Family — The Historical Archive

A static family-history site covering the de Courcey, Alloway, Strasburg, Scott and Heaton families.

Published with GitHub Pages: **https://cycle-vlog.github.io/deCourcey-family/**

- `index.html` — main archive page (tree, stories, films, sources)
- `explorer.html` — interactive explorer & map
- `documents/` — research dossiers
- `assets/` — photos, video films, artifacts

Living people are shown by initial only until they approve publication.
Suggestions, corrections and photos go through the **Edit** button on any panel.

## Notes for maintainers

This is a published mirror. Panels are identified by opaque refs (`REF-001` … `REF-061`);
the ref → person map is kept locally and is not part of this repository.
On github.io the panel form posts to FormSubmit (free form→email relay, endpoint alias
`aa9e39dc…`, which forwards to John's inbox); text notes go through its JSON endpoint and
notes with photos go through a hidden multipart form to the same endpoint, then land on
`thanks.html`. The local Tailscale copy still posts to `suggest_server.py`.
