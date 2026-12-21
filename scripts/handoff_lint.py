#!/usr/bin/env python3
"""handoff lint: read-only drift checks for a repo's .handoff/ memory.

Usage: python3 handoff_lint.py [repo-path]   (default: current directory)

Reports drift the hooks can't see:
  - task files whose folder (inbox/now/done) disagrees with frontmatter status,
    and task files sitting in the tasks/ root
  - backticked paths in MAP.md that exist nowhere in the repo (shorthand like
    `money.ts` under a `src/lib/` bullet matches any path ending in it)
  - leftover <UPPER_CASE> template placeholders
  - STATUS.md over its budget (25 lines, 3,000 characters, 300 per line)
  - STATUS.md links: backticked paths that don't exist (dead pointers), and
    "Next:" lines that name no task, plan or doc (missing pointers)
  - the newest CHANGELOG.md entries longer than one short line (history, not specs)
  - tasks/now/ holding more than NOW_MAX tasks (it is the small active set)
  - overflow notes in handoffs/ older than HANDOFF_STALE_DAYS (absorb and delete)
  - folder CONTEXT.md files that fell behind their folder: files added or
    removed there, or STALE_COMMITS+ commits there, since the note was last
    committed (subfolders with their own CONTEXT.md are theirs, not the parent's)
  - backticked paths in a CONTEXT.md that exist nowhere in the repo

Never writes anything. Exit codes: 0 clean, 1 findings, 2 nothing to lint.
Stdlib only.
"""
import datetime
import os
import re
import subprocess
import sys

AGENT_DIR = ".handoff"
TASK_FOLDERS = ("inbox", "now", "done")
TASKS_ROOT_ALLOWED = ("WORKFLOW.md", "TEMPLATE.md", ".gitkeep")
# STATUS budget: keep in step with hooks/_common.py (a test checks they match).
STATUS_MAX_LINES = 25
STATUS_MAX_CHARS = 3000
STATUS_MAX_LINE_CHARS = 300
CHANGELOG_ENTRY_MAX = 400   # one line that links the spec, not the spec itself
CHANGELOG_RECENT = 20       # only the newest entries are checked; old history stays as it is
NOW_MAX = 10
HANDOFF_STALE_DAYS = 14
NEXT_LINE = re.compile(r"\bnext( step)?:", re.IGNORECASE)
MD_LINK = re.compile(r"\]\(([^)\s]+)\)")
DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})-")
STALE_COMMITS = 10
PLACEHOLDER = re.compile(r"<[A-Z][A-Z0-9_]{2,}>")
BACKTICK = re.compile(r"`([^`\n]+)`")
STATUS_LINE = re.compile(r"^status:\s*['\"]?(\w+)", re.MULTILINE)
EXTENSION = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,5}$")
# A bare name (no folder) counts as a file only with a real file extension, so
# `order.paid`, `stores.name` or `api.orders.list` (code identifiers) are not paths.
FILE_EXTENSIONS = frozenset("""
    py pyi ipynb js jsx mjs cjs ts tsx mts cts vue svelte astro rb go rs java kt kts
    swift m mm c h cc cpp hpp cs fs php pl lua dart scala ex exs erl clj sh bash zsh
    fish ps1 bat sql prisma graphql gql proto md mdx markdown rst txt adoc json jsonc
    json5 yaml yml toml ini cfg conf env lock xml html htm css scss sass less csv tsv
    svg png jpg jpeg gif webp ico pdf wasm tf hcl nix gradle mk cmake dockerfile
""".split())
PATHLIKE = re.compile(r"[\w.\-/]+")
BARE_DOTNAME = re.compile(r"\.[\w-]+")  # `.py`, `.env`: extensions or untracked dotfiles


def git(root, *args):
    """stdout of a git command, or None on any error."""
    try:
        out = subprocess.run(["git", "-C", root] + list(args),
                             capture_output=True, text=True, timeout=30)
        return out.stdout if out.returncode == 0 else None
    except Exception:
        return None


def find_root(start):
    top = git(start, "rev-parse", "--show-toplevel")
    if top and top.strip():
        return top.strip()
    cur = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(cur, AGENT_DIR)):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return os.path.abspath(start)
        cur = parent


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except Exception:
        return None


def path_tokens(text):
    """Backticked tokens that look like file or folder paths."""
    found = []
    for tok in BACKTICK.findall(text):
        tok = tok.strip()
        if tok.startswith(("http:", "https:", "-", "~", "/")):
            continue
        tok = re.sub(r":\d+(-\d+)?$", "", tok)  # strip :line suffixes
        if not PATHLIKE.fullmatch(tok) or BARE_DOTNAME.fullmatch(tok):
            continue
        ext = EXTENSION.search(tok)
        if "/" in tok or (ext and ext.group(0)[1:].lower() in FILE_EXTENSIONS):
            found.append(tok)
    return found


def check_tasks(base):
    issues = []
    tasks = os.path.join(base, "tasks")
    if not os.path.isdir(tasks):
        return issues
    for name in sorted(os.listdir(tasks)):
        full = os.path.join(tasks, name)
        if os.path.isfile(full) and name not in TASKS_ROOT_ALLOWED:
            issues.append("tasks/{} sits in the tasks/ root; move it into "
                          "inbox/, now/ or done/".format(name))
    for folder in TASK_FOLDERS:
        d = os.path.join(tasks, folder)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if not name.endswith(".md"):
                continue
            m = STATUS_LINE.search(read(os.path.join(d, name)) or "")
            if m and m.group(1) != folder:
                issues.append("tasks/{}/{} has status '{}' but sits in {}/".format(
                    folder, name, m.group(1), folder))
            elif not m:
                issues.append("tasks/{}/{} has no frontmatter status".format(folder, name))
    return issues


class RepoPaths:
    """Answers "does this path exist anywhere?" for shorthand references.

    MAP.md and CONTEXT.md often name files relative to a parent bullet or
    folder (`money.ts` under `src/lib/`), so a token counts as present when it
    exists at the given base OR any tracked/untracked (not ignored) path ends
    with it at a path-segment boundary.
    """

    def __init__(self, root):
        self.root = root
        out = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        files = [p for p in (out or "").split("\0") if p]
        self.suffixes = set()
        for p in files:
            parts = p.split("/")
            for i in range(len(parts)):
                tail = "/".join(parts[i:])
                self.suffixes.add(tail)
                # every folder suffix too, so `features/auth/` matches
                for j in range(i + 1, len(parts)):
                    self.suffixes.add("/".join(parts[i:j]))

    def exists(self, tok, *bases):
        for b in bases:
            if os.path.exists(os.path.join(self.root, b, tok)):
                return True
        return tok.rstrip("/") in self.suffixes


def check_map(root, base, paths):
    text = read(os.path.join(base, "MAP.md"))
    if not text:
        return []
    return ["MAP.md: `{}` not found anywhere in the repo".format(tok)
            for tok in dict.fromkeys(path_tokens(text))
            if not paths.exists(tok, "", AGENT_DIR)]


def check_placeholders(base):
    issues = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in ("tasks", "handoffs", "docs")]
        for name in sorted(filenames):
            if not name.endswith(".md"):
                continue
            full = os.path.join(dirpath, name)
            found = sorted(set(PLACEHOLDER.findall(read(full) or "")))
            if found:
                issues.append("{}: template placeholder(s) left: {}".format(
                    os.path.relpath(full, base), ", ".join(found)))
    return issues


def check_status(base):
    text = read(os.path.join(base, "STATUS.md"))
    if not text:
        return []
    lines = text.rstrip("\n").split("\n")
    long_lines = sum(1 for ln in lines if len(ln) > STATUS_MAX_LINE_CHARS)
    if (len(lines) > STATUS_MAX_LINES or len(text) > STATUS_MAX_CHARS or long_lines):
        return ["STATUS.md is {} lines, {:,} characters, {} line{} over {} characters "
                "(budget {} lines, {:,} characters); run handoff_tidy.py --archive-status, "
                "then rewrite it in place and move detail to CHANGELOG.md / tasks/ / "
                "handoffs/".format(len(lines), len(text), long_lines,
                                   "" if long_lines == 1 else "s", STATUS_MAX_LINE_CHARS,
                                   STATUS_MAX_LINES, STATUS_MAX_CHARS)]
    return []


def status_link_exists(root, tok, paths):
    """A STATUS pointer (a path with a folder in it) must resolve exactly, from the
    repo root or from .handoff/. Bare names are not treated as pointers."""
    if "/" not in tok.rstrip("/"):
        return True  # bare names (`x.py`, `example.com`) are not pointers
    tok = tok.rstrip("/")
    return any(os.path.exists(os.path.join(root, b, tok)) for b in ("", AGENT_DIR))


def check_status_links(root, base, paths):
    text = read(os.path.join(base, "STATUS.md"))
    if not text:
        return []
    issues = []
    tokens = path_tokens(text) + [t for t in MD_LINK.findall(text)
                                  if not t.startswith(("http:", "https:", "#", "mailto:"))]
    for tok in dict.fromkeys(tokens):
        if not status_link_exists(root, tok, paths):
            issues.append("STATUS.md: `{}` does not exist (moved, renamed or closed?); "
                          "point it at the current file".format(tok))
    for ln in text.split("\n"):
        if NEXT_LINE.search(ln) and not path_tokens(ln) and not MD_LINK.search(ln):
            issues.append("STATUS.md: a \"Next\" line names no task, plan or doc, so the "
                          "next session can't find the detail: \"{}\"".format(
                              ln.strip()[:120]))
    return issues


def check_changelog(base):
    text = read(os.path.join(base, "CHANGELOG.md")) or ""
    entries = [ln for ln in text.split("\n") if ln.startswith("- `")][:CHANGELOG_RECENT]
    long_entries = [ln for ln in entries if len(ln) > CHANGELOG_ENTRY_MAX]
    if not long_entries:
        return []
    return ["CHANGELOG.md: {} of the newest {} entries are over {} characters (longest "
            "{:,}); keep entries to one line that links the spec or PR".format(
                len(long_entries), len(entries), CHANGELOG_ENTRY_MAX,
                max(len(e) for e in long_entries))]


def check_now(base):
    d = os.path.join(base, "tasks", "now")
    if not os.path.isdir(d):
        return []
    names = [n for n in os.listdir(d) if n.endswith(".md")]
    if len(names) > NOW_MAX:
        return ["tasks/now/ holds {} tasks (keep it to {} or fewer): move finished ones "
                "to done/ and parked ones to inbox/".format(len(names), NOW_MAX)]
    return []


def check_handoffs(base):
    d = os.path.join(base, "handoffs")
    if not os.path.isdir(d):
        return []
    today = datetime.date.today()
    old = []
    for name in sorted(os.listdir(d)):
        m = DATE_PREFIX.match(name)
        if not (m and name.endswith(".md")):
            continue
        try:
            days = (today - datetime.date.fromisoformat(m.group(1))).days
        except ValueError:
            continue
        if days > HANDOFF_STALE_DAYS:
            old.append(name)
    if not old:
        return []
    return ["{} handoff note{} older than {} days (absorb what lasts into STATUS / tasks / "
            "CHANGELOG, then delete): {}".format(len(old), "" if len(old) == 1 else "s",
                                                 HANDOFF_STALE_DAYS, ", ".join(old[:5])
                                                 + (" …" if len(old) > 5 else ""))]


def context_files(root):
    out = git(root, "ls-files", "-z")
    if out is None:
        return []
    return sorted(p for p in out.split("\0")
                  if p and os.path.basename(p) == "CONTEXT.md"
                  and not p.startswith(AGENT_DIR + "/"))


def check_context(root, paths):
    issues = []
    ctxs = context_files(root)
    folders = {os.path.dirname(p) for p in ctxs}
    for ctx in ctxs:
        folder = os.path.dirname(ctx)
        label = (folder + "/") if folder else "the repo root"
        # Subfolders with their own CONTEXT.md own their changes.
        owned_elsewhere = [f for f in folders if f != folder
                           and (folder == "" or f.startswith(folder + "/"))]

        def mine(path):
            return not any(path.startswith(f + "/") for f in owned_elsewhere)

        last = (git(root, "log", "-1", "--format=%H", "--", ctx) or "").strip()
        if last:
            log = git(root, "log", "--format=@%H", "--name-status", "--no-renames",
                      last + "..HEAD", "--", folder or ".") or ""
            commits = 0
            structural = set()
            sha_paths = []
            for line in log.splitlines() + ["@"]:
                if line.startswith("@"):
                    if any(mine(p) for _, p in sha_paths):
                        commits += 1
                        structural.update(p for st, p in sha_paths
                                          if st in ("A", "D") and mine(p))
                    sha_paths = []
                elif "\t" in line:
                    st, p = line.split("\t", 1)
                    if p != ctx:
                        sha_paths.append((st[:1], p))
            if structural:
                issues.append("{}: {} file{} added or removed in {} since it was last "
                              "updated ({} commit{}); check it still describes the "
                              "folder".format(ctx, len(structural),
                                              "" if len(structural) == 1 else "s", label,
                                              commits, "" if commits == 1 else "s"))
            elif commits >= STALE_COMMITS:
                issues.append("{}: {} commits touched {} since it was last updated; "
                              "check it still describes the folder".format(ctx, commits, label))
        text = read(os.path.join(root, ctx)) or ""
        for tok in dict.fromkeys(path_tokens(text)):
            if not paths.exists(tok, folder, ""):
                issues.append("{}: `{}` not found anywhere in the repo".format(ctx, tok))
    return issues


def main(argv):
    root = find_root(argv[1] if len(argv) > 1 else os.getcwd())
    base = os.path.join(root, AGENT_DIR)
    if not os.path.isdir(base):
        print("handoff lint: no {}/ in {}; nothing to lint".format(AGENT_DIR, root))
        return 2
    paths = RepoPaths(root)
    sections = [
        ("Tasks", check_tasks(base)),
        ("MAP.md paths", check_map(root, base, paths)),
        ("Placeholders", check_placeholders(base)),
        ("STATUS.md size", check_status(base)),
        ("STATUS.md links", check_status_links(root, base, paths)),
        ("CHANGELOG.md entries", check_changelog(base)),
        ("tasks/now/", check_now(base)),
        ("Handoff notes", check_handoffs(base)),
        ("Folder CONTEXT.md", check_context(root, paths)),
    ]
    total = sum(len(items) for _, items in sections)
    if not total:
        print("handoff lint: no issues in {}".format(root))
        return 0
    print("handoff lint: {} issue{} in {}".format(total, "" if total == 1 else "s", root))
    for title, items in sections:
        if items:
            print("\n{}:".format(title))
            for item in items:
                print("  - " + item)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
