# WNAC audio demo

Standalone, buildless audio-comparison website for **Wavescale Neural Audio
Codec**. It can be hosted on GitHub Pages without a backend, GPU, Node.js,
external fonts, analytics, or a JavaScript framework.

The repository contains the page and an empty audio manifest. No example audio
or listening-test participant data have been copied or published.

## Preview locally

From this directory:

```bash
python -m http.server 8080 --bind 127.0.0.1
```

Open `http://localhost:8080/`. In VS Code Remote SSH, forward port **8080** in
the Ports panel and use the forwarded address. Opening `index.html` directly
as a file does not allow the browser to fetch `samples.json` reliably.

## Add listening examples

1. Select source excerpts and model outputs that may be publicly redistributed.
2. Copy only the selected audio into `audio/`, preserving the same source
   excerpt across methods. Do not copy datasets, evaluation trees, symlinks,
   personal metadata, or model checkpoints.
3. Edit `samples.json`. Keep both section arrays, even if one is empty.
4. Validate before publishing:

```bash
python tools/validate.py --require-audio
python -m unittest discover -s tests
```

The following is a **manifest format example**, not an existing measurement or
an included audio sample. Replace the names and paths with actual files:

```json
{
  "version": 1,
  "paper_url": null,
  "reconstruction": [
    {
      "id": "speech-01",
      "title": "Speech example",
      "domain": "speech",
      "bitrate_kbps": 8.0,
      "caption": "Describe the actual recording and provide its source or attribution.",
      "audio": {
        "reference": "audio/reconstruction/speech-01/original.wav",
        "dac": "audio/reconstruction/speech-01/dac.wav",
        "wnac": "audio/reconstruction/speech-01/wnac.wav"
      }
    }
  ],
  "generation": []
}
```

- Domains: `speech`, `music`, `environment`. They are browsing labels, not an
  evaluation-set redefinition.
- Reconstruction methods: `reference`, `dac`, `sat`, `snac`, `wnac`.
- Generation methods: `reference`, `dac_next_stage`, `dac_next_token`, `sat`,
  `snac`, `sequential`, `reordered`, `blockwise`, `balanced`.
- Each row needs `reference` and at least one model output. Columns are shown
  only for methods with audio in the current selection.
- Generation rows also need `settings`, a short string specifying the actual
  CFG, temperature, sampling seed, checkpoint, and other relevant conditions.
- `caption` and `settings` are displayed as text, never interpreted as HTML.
- Paths must be local to `audio/`, without spaces or parent-directory segments.
  WAV, MP3, OGG, M4A, and FLAC are accepted paths; browser codec support varies.
  WAV is a straightforward choice when avoiding additional lossy encoding.
- Do not individually normalize or enhance model outputs for comparison.
  Document any common listening-only processing applied to an entire example.
- Add the actual public paper URL to `paper_url` to show the paper button.

The players load audio on demand, pause other players when playback starts,
and optionally match the playback position when comparing one example.

## Publish as a separate GitHub Pages repository

This site is deliberately separate from the model's public source export.
Keep its Git repository inside this directory, separate from the research
workspace's repository.

After adding audio and checking the page, create an empty public repository
named **WNAC-demo** on GitHub (do not auto-create a README). Then:

```bash
git init
git symbolic-ref HEAD refs/heads/main
git add index.html styles.css app.js samples.json assets audio tools tests README.md .gitignore .nojekyll
git commit -m "Add WNAC audio demo"
git remote add origin https://github.com/ysc1227/WNAC-demo.git
git push -u origin main
```

In that repository, choose **Settings → Pages → Deploy from a branch → main →
/(root) → Save**. See the [official publishing instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

If the GitHub CLI is installed and authenticated, the repository creation and
Pages setup can also be done from the command line instead of the web UI:

```bash
# If not authenticated yet, complete the browser login first:
gh auth login --hostname github.com --git-protocol https --web

# After git init/add/commit, instead of the remote-add and push commands above:
gh repo create ysc1227/WNAC-demo --public --source=. --remote=origin --push
gh api --method POST repos/ysc1227/WNAC-demo/pages \
  -f 'source[branch]=main' -f 'source[path]=/'
```

References: [gh repo create](https://cli.github.com/manual/gh_repo_create),
[Pages API](https://docs.github.com/en/rest/pages/pages#create-a-github-pages-site).
Both publishing paths make the selected site files and audio public. Run only
after reviewing the contents. Do not run both repository-creation alternatives.

The expected address after successful deployment is
`https://ysc1227.github.io/WNAC-demo/`. This address is not a deployment claim.
Once it works, add this to the main WNAC README:

```markdown
[Audio Demo](https://ysc1227.github.io/WNAC-demo/)
```

GitHub Pages has a 1 GB published-site limit. Keep this repository to curated
examples rather than uploading the complete evaluation set. See
[GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits).
