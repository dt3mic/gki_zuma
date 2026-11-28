# pixel-mm: restore CP2A synchronous mmap read-ahead

> [!IMPORTANT]
> This patch is for a full Pixel device tree (`kernel_pixel` /
> `private/google-modules`). It rebuilds `vh_mm.ko`, which lives in the vendor
> ramdisk, so a GKI-only `Image` build cannot use it. For this fork's GKI
> builds, `.github/scripts/gki_sync_readahead.py` removes the hook call from
> `kernel/common/mm/filemap.c` instead; the `kernel-fixes` action runs it
> automatically.

Standalone patch for Google's Pixel `vh` module:

- Upstream commit: [`f22a31c5` — mm: restore CP2A synchronous mmap read-ahead behavior](https://gitlab.com/inwaves/kernel_pixel/-/commit/f22a31c548dfd9f55d910790eec96ee2343794cb)
- Base revision: [`cb1a4cb7`](https://gitlab.com/inwaves/kernel_pixel/-/commit/cb1a4cb7239fb53216e2b95494584a546687443f) (the commit's parent)
- Source tree: `private/google-modules/soc/gs`
- Files touched: `pixel_mm.h`, `kernel/mm/filemap.c`, `kernel/mm/vh_mm_init.c`

The patch was verified to apply cleanly with `git apply --check` against the
three parent-revision files. If your Pixel branch has diverged, expect to need
`patch -p1 -F3` (fuzz) or a manual rebase of the hunks.

## What it changes

Android 17 QPR1 (CP3A) made
`/sys/kernel/vendor_mm/filemap/async_readahead_adj_enable` suppress **both**
asynchronous and synchronous mmap read-ahead once free swap drops below
`/sys/kernel/vendor_mm/filemap/swap_free_threshold_mb` (20 MiB by default).
The synchronous suppression defeats read-ahead batching and makes cold mmap
reads much slower.

This patch removes only the synchronous part:

- Drops `vh_do_sync_mmap_readahead()` from `pixel_mm.h`.
- Folds `vh_mmap_readahead_adj()` back into `vh_do_async_mmap_readahead()` in
  `filemap.c` and deletes the synchronous callback.
- Stops registering `android_vh_do_sync_mmap_readahead` in `vh_mm_init.c`.

The asynchronous policy and the existing sysfs knobs are unchanged.

## Apply

Run from the root of the Pixel kernel/module checkout (the directory that
contains `private/google-modules`):

```sh
git apply -p1 .github/patches/pixel-mm/0001-mm-restore-cp2a-synchronous-mmap-readahead.patch
```

Or with plain `patch`:

```sh
patch -p1 < .github/patches/pixel-mm/0001-mm-restore-cp2a-synchronous-mmap-readahead.patch
```

## Verify

```sh
grep -rn "vh_do_sync_mmap_readahead" private/google-modules/soc/gs/drivers/soc/google/vh/
```

should return no matches, and the module should build without warnings about
an unused `vh_do_sync_mmap_readahead`.
