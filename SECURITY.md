# Security and content safety

This repository distributes original source code, build and test tooling,
native 3DS patch stacks, documentation, tracked community patches listed in
[patches/nds/manifest.json](patches/nds/manifest.json), pre-exported Strategy
Guide assets, and browser VCDIFF patch chunks via GitHub Releases. It must **not** contain complete
Nintendo DS or Nintendo 3DS ROM images, CIA/3DS packages, extracted ROM
binaries, `.pak` or `.narc` dumps, save files, executables, private extensions
(`patches/local/`), or credentials.

## Verify downloads and patches

- Upstream NDS patch inputs are pinned by SHA-256 in
  [patches/nds/manifest.json](patches/nds/manifest.json), and 3DS upstreams are
  pinned in [upstream.lock](upstream.lock).
- Browser patcher releases record SHA-256 digests in
  [the published manifest](https://unwritten.pokebw.dev/patcher/manifest.json). The
  browser patcher verifies input and output hashes locally.
- If a downloaded patch or artifact fails checksum verification, delete it and
  download it again from the official repository or release page.

## Reporting a problem

For an accidentally published ROM, CIA, extracted game binary, private patch,
save file containing personal data, credential, or security vulnerability
(including in the Strategy Guide PWA or `relay/`), use GitHub's private
**Security → Report a vulnerability** option. Do not repost or attach the
prohibited or sensitive file in a public issue or pull request.

For an ordinary gameplay bug, broken link, or checksum mismatch, open a public
issue without attaching prohibited files.

## Maintainer response

If prohibited or sensitive content is discovered, maintainers should:

1. Restrict or remove public access to the affected file, release asset, or deployment.
2. Rotate any exposed credential, token, or signing key.
3. Purge the affected Git history when necessary.
4. Regenerate affected release artifacts, publish updated checksums, and verify the content-safety checks pass before restoring distribution.
