#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Drop the synchronous mmap read-ahead vendor hook from a GKI tree.

Android 17 QPR1 (CP3A) extended the Pixel vh_mm vendor module's
async_readahead_adj_enable knob to synchronous mmap read-ahead. The module
lives in the vendor ramdisk (vendor_boot), so a GKI-only kernel image cannot
replace it. Removing the hook invocation from mm/filemap.c makes the stock
module's registration inert for the synchronous path while keeping the
asynchronous policy untouched.

The tracepoint definition is left intact so vh_mm.ko still registers
successfully; only the call site is removed.

Run from the root of the GKI common tree. Prints one of:

    applied          the hook call was removed
    already_applied  the hook call is already gone
    not_applicable   this tree has no synchronous mmap read-ahead hook
"""

from __future__ import annotations

import pathlib
import re
import sys

FILEMAP = pathlib.Path("mm/filemap.c")
HOOKS = pathlib.Path("include/trace/hooks/mm.h")

# The synchronous hook is the only one taking (vmf, &skip); the async hook
# passes the folio as well. Match the whole block so the async twin and its
# own skip variable are left alone.
SYNC_HOOK_BLOCK = re.compile(
    r"\n\tbool skip = false;\n"
    r"\n"
    r"\ttrace_android_vh_do_sync_mmap_readahead\(vmf, &skip\);\n"
    r"\tif \(skip\)\n"
    r"\t\treturn fpin;\n"
)


def main() -> int:
    if not FILEMAP.is_file():
        print("not_applicable")
        return 0

    source = FILEMAP.read_text()

    if "trace_android_vh_do_sync_mmap_readahead" not in source:
        # Distinguish a tree that never had the hook (5.10/5.15) from one
        # where the call was already removed. The tracepoint declaration is
        # the reliable marker: it is kept even when the call site is gone.
        hooks = HOOKS.read_text() if HOOKS.is_file() else ""
        if "android_vh_do_sync_mmap_readahead" in hooks:
            print("already_applied")
        else:
            print("not_applicable")
        return 0

    patched, replacements = SYNC_HOOK_BLOCK.subn("\n", source, count=1)
    if replacements != 1:
        print(
            "error: found the sync mmap read-ahead hook but not the expected block",
            file=sys.stderr,
        )
        return 1

    if "trace_android_vh_do_async_mmap_readahead" not in patched:
        print("error: async mmap read-ahead hook disappeared", file=sys.stderr)
        return 1

    FILEMAP.write_text(patched, newline="\n")
    print("applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
