#!/usr/bin/env python3
"""Search a GitLab project's issues and merge requests, every state, for each
of several terms: GHC's tracker by default, before drafting an issue.

Usage: python3 tools/glab-search.py [--project P] [--hostname H] TERM...
       python3 tools/glab-search.py --self-test

For each TERM, `glab api` is asked for the issues and the merge requests
of project P (ghc/ghc) on host H (gitlab.haskell.org) whose title
or description holds it, open, closed and merged alike, a hundred a page
and page after page until a page comes back short, by GET alone, so nothing
is written. Each term's hits are printed under a `## TERM` line, an issue
`#IID`, a merge request `!IID`, with its state and title; then every hit
once, with the terms that found it, the most found first. glab's own
credential is used, and nothing of it is printed.

A term finding more than 5000 of either kind is refused, to be narrowed.

GitLab matched a hyphenated flag only whole: on 2026-12-06 `finfo-table-map`
found https://gitlab.haskell.org/ghc/ghc/-/work_items/25269, whose title says
`-finfo-table-map`, and `info-table-map` did not. So give a flag by its whole
name less its dash, a TERM beginning with `-` being taken for an option.

Exit 0 when the searches ran, found or not, 2 on a usage error, a request
glab refused or answered with anything but JSON, its message or answer
printed, or a term refused.
"""

import json
import subprocess
import sys
import urllib.parse

KINDS = ('issues', 'merge_requests')
PER_PAGE = 100
MAX_PAGES = 50


class Refused(Exception):
    pass


def glab(hostname, path):
    """The JSON glab api returns for PATH, by GET."""
    try:
        r = subprocess.run(['glab', 'api', '--hostname', hostname, '-X', 'GET',
                            path], capture_output=True, text=True)
    except OSError as e:
        raise Refused(f'glab: {e}')
    if r.returncode != 0:
        raise Refused(f'glab api {path}: {r.stderr.strip()[:300]}')
    try:
        return json.loads(r.stdout or '[]')
    except json.JSONDecodeError:
        raise Refused(f'glab api {path}: not JSON: {r.stdout.strip()[:300]}')


def search(project, term, kind, get):
    """Every hit of TERM among KIND, page after page."""
    hits = []
    for page in range(1, MAX_PAGES + 1):
        path = (f'projects/{urllib.parse.quote(project, safe="")}/{kind}'
                f'?search={urllib.parse.quote(term, safe="")}&state=all'
                f'&per_page={PER_PAGE}&page={page}')
        got = get(path)
        hits += got
        if len(got) < PER_PAGE:
            return hits
    raise Refused(f'"{term}" finds over {MAX_PAGES * PER_PAGE} {kind}:'
                  ' narrow it')


def report(project, terms, get):
    out, found = [], {}
    for term in terms:
        rows = []
        for kind in KINDS:
            mark = '#' if kind == 'issues' else '!'
            for h in search(project, term, kind, get):
                key = (mark, h['iid'])
                found.setdefault(key, [h, []])[1].append(term)
                rows.append(f'{mark}{h["iid"]} {h["state"]} {h["title"]}')
        out.append(f'## {term}: {len(rows)} hits')
        out += rows
    out.append(f'## every hit, {len(found)}, by the terms that found it')
    for (mark, iid), (h, ts) in sorted(found.items(),
                                       key=lambda x: (-len(x[1][1]), x[0])):
        out.append(f'{mark}{iid} {h["state"]} {h["title"]}  ['
                   + '; '.join(ts) + ']')
    return out


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    project, hostname, terms = 'ghc/ghc', 'gitlab.haskell.org', []
    i = 0
    while i < len(argv):
        if argv[i] in ('--project', '--hostname'):
            if i + 1 >= len(argv):
                print(f'glab-search: {argv[i]} wants a value', file=sys.stderr)
                return 2
            if argv[i] == '--project':
                project = argv[i + 1]
            else:
                hostname = argv[i + 1]
            i += 2
        elif argv[i].startswith('-'):
            print(__doc__.split('\n\n')[1], file=sys.stderr)
            return 2
        else:
            terms.append(argv[i])
            i += 1
    if not terms:
        print(__doc__.split('\n\n')[1], file=sys.stderr)
        return 2
    try:
        print('\n'.join(report(project, terms,
                               lambda p: glab(hostname, p))))
    except Refused as e:
        print(f'glab-search: {e}', file=sys.stderr)
        return 2
    return 0


def self_test():
    """A fake tracker: a term with 230 issues, past two full pages (the
    copies' one page of a hundred kept the first hundred alone), a term
    in an issue and a merge request both, and a term found nowhere."""
    issues = [{'iid': k, 'state': 'opened', 'title': f'big {k}'}
              for k in range(1, 231)]
    shared = {'iid': 1007, 'state': 'closed', 'title': 'both'}
    mr = {'iid': 9, 'state': 'merged', 'title': 'both, merged'}
    asked = []

    def get(path):
        asked.append(path)
        q = urllib.parse.parse_qs(path.split('?', 1)[1])
        kind = path.split('?')[0].rsplit('/', 1)[1]
        term, page = q['search'][0], int(q['page'][0])
        assert q['state'] == ['all'] and path.startswith('projects/ghc%2Fghc/')
        pool = {('big', 'issues'): issues, ('both', 'issues'): [shared],
                ('both', 'merge_requests'): [mr],
                ('again', 'issues'): [shared]}.get((term, kind), [])
        return pool[(page - 1) * PER_PAGE:page * PER_PAGE]

    failures = []
    out = report('ghc/ghc', ['big', 'both', 'again', 'a b/c'], get)
    if '## big: 230 hits' not in out or '#230 opened big 230' not in out:
        failures.append('the third page of "big" lost')
    if out[out.index('## both: 2 hits') + 1:][:2] != [
            '#1007 closed both', '!9 merged both, merged']:
        failures.append(f'"both" printed as {out}')
    if '## a b/c: 0 hits' not in out or not any('a%20b%2Fc' in p
                                                for p in asked):
        failures.append('a term with a space and a slash not quoted')
    head = '## every hit, 232, by the terms that found it'
    if head not in out or out[out.index(head) + 1:][:2] != [
            '#1007 closed both  [both; again]',
            '!9 merged both, merged  [both]']:
        failures.append(f'the union misordered: {out[-233:-230]}')

    def endless(path):
        return [{'iid': 1, 'state': 'opened', 'title': 'x'}] * PER_PAGE
    try:
        search('ghc/ghc', 'x', 'issues', endless)
        failures.append('an endless search not refused')
    except Refused:
        pass
    # glab-search-02: glab api exiting 0 with a reply that is not JSON.
    real = subprocess.run
    subprocess.run = lambda *a, **k: subprocess.CompletedProcess(
        a, 0, '<html>busy</html>\n', '')
    try:
        glab('h', 'p')
        failures.append('a reply that is not JSON taken')
    except Refused:
        pass
    except Exception as e:
        failures.append(f'a reply that is not JSON: {type(e).__name__}')
    finally:
        subprocess.run = real
    for f in failures:
        print('FAIL ' + f)
    print(f'glab-search self-test: {len(failures)} failures')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
