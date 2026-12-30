"""The checks of ~/slop's shared tools and documents, run by `check-all tools`.

`{bin}` is the shared bin directory (`~/.claude/bin`), `{root}` this
directory, `tools/`. Every tool's self-test, the two linters over the Python
and the shell here, the mechanical document passes over every tracked `.md`,
the defect records in both directions, the source lint and the mutants.
check-doc-refs' and check-doc-examples' self-tests read a configured
repository's settings, sources and README, so they run from horde-ad, whose
rows reach every branch but the makefile and option-parser ones; LambdaHack's
checks run the reference checker over its rows, which reach those.

A linter that cannot be found is a finding and not a skip: a probe decides
and its silence fails the step by name. The reference check is BLOCKED at
exit 2 with a sibling checkout unmounted, and the citation check with a
foreign clone absent or lacking a pinned commit, which check-all reports
as a check that did not happen, never as one that passed.
"""

SCAN = ['.']
# The mutants step compiles bang-lazy-check's probes for every one of its mutants.
TIMEOUT = 3600

# One run of the checker over every document: each takes the list and
# aggregates as check-all does, a failure over a document that could not be
# checked, so no loop re-derives the verdict here. What is left to say is
# that the pass did not happen: a root that cannot be entered or a listing
# with nothing in it, git failing among its causes, is 2 with its reason. A
# status the checkers do not define reaches check-all as it is, and anything
# but 0 and 2 is a failure there.
DOCS = ('cd "{root}/.." || { echo "cannot enter the repository root"; exit 2; }; '
        "readarray -t docs < <(git ls-files '*.md'); "
        '[ ${#docs[@]} -gt 0 ] || { echo "git lists no tracked Markdown file, or could not be run; nothing checked"; exit 2; }; '
        'python3 tools/%s "${docs[@]}"')

STEPS = [
    ('ab-time self-test', ['python3', '{root}/ab-time.py', '--self-test']),
    ('bang-drops self-test', ['python3', '{root}/bang-drops.py', '--self-test']),
    ('bang-lazy-check self-test', ['python3', '{root}/bang-lazy-check.py', '--self-test']),
    ('bench-baseline self-test', ['python3', '{root}/bench-baseline.py', '--self-test']),
    ('box-audit self-test', ['python3', '{root}/box-audit.py', '--self-test']),
    ('cachegrind-per-call self-test', ['python3', '{root}/cachegrind-per-call.py', '--self-test']),
    ('captured-unbox self-test', ['python3', '{root}/captured-unbox.py', '--self-test']),
    ('cg-read self-test', ['python3', '{root}/cg-read.py', '--self-test']),
    ('check-doc-examples self-test', ['python3', '{root}/check-doc-examples.py', '--self-test'], '{root}/../horde-ad'),
    ('check-doc-refs self-test', ['python3', '{root}/check-doc-refs.py', '--self-test'], '{root}/../horde-ad'),
    ('check-doc-wrap self-test', ['python3', '{root}/check-doc-wrap.py', '--self-test']),
    ('check-plan-citations self-test', ['python3', '{root}/check-plan-citations.py', '--self-test'], '{root}/..'),
    ('codeonly self-test', ['python3', '{root}/codeonly.py', '--self-test']),
    ('commit-wrap self-test', ['python3', '{root}/commit-wrap.py', '--self-test']),
    ('compile-cost self-test', ['python3', '{root}/compile-cost.py', '--self-test']),
    ('core-diff self-test', ['python3', '{root}/core-diff.py', '--self-test']),
    ('cpu-queue self-test', ['python3', '{root}/cpu-queue.py', '--self-test']),
    ('ctime-diff self-test', ['python3', '{root}/ctime-diff.py', '--self-test']),
    ('ctx-size self-test', ['python3', '{root}/ctx-size.py', '--self-test']),
    ('glab-search self-test', ['python3', '{root}/glab-search.py', '--self-test']),
    ('hascallstack self-test', ['python3', '{root}/hascallstack.py', '--self-test']),
    ('heading-outline self-test', ['python3', '{root}/heading-outline.py', '--self-test']),
    ('hpc-untaken self-test', ['python3', '{root}/hpc-untaken.py', '--self-test']),
    ('lazy-reads self-test', ['python3', '{root}/lazy-reads.py', '--self-test']),
    ('loop-reloads self-test', ['python3', '{root}/loop-reloads.py', '--self-test']),
    ('memguard self-test', ['bash', '{root}/memguard.sh', '--self-test']),
    ('NCG-battery battery self-test', ['python3', '{root}/NCG-battery/battery.py', '--self-test']),
    ('NCG-battery inputs self-test', ['python3', '{root}/NCG-battery/inputs.py', '--self-test']),
    ('NCG-battery ManyBasicBlocks generator', ['python3', '{root}/NCG-battery/inputs.py', 'generated',
                                               '{root}/NCG-battery/pins/gen-ManyBasicBlocks.py']),
    ('NCG-battery nbcmp self-test', ['python3', '{root}/NCG-battery/nbcmp.py', '--self-test']),
    ('NCG-battery pkgcmp self-test', ['python3', '{root}/NCG-battery/pkgcmp.py', '--self-test']),
    ('NCG-battery perfcmp self-test', ['python3', '{root}/NCG-battery/perfcmp.py', '--self-test']),
    ('NCG-battery a2tcmp self-test', ['python3', '{root}/NCG-battery/a2tcmp.py', '--self-test']),
    ('NCG-battery a2tcells self-test', ['python3', '{root}/NCG-battery/a2tcells.py', '--self-test']),
    ('NCG-battery alone self-test', ['python3', '{root}/NCG-battery/alone.py', '--self-test']),
    ('NCG-battery rebuild self-test', ['python3', '{root}/NCG-battery/rebuild.py', '--self-test']),
    ('NCG-battery label self-test', ['python3', '{root}/NCG-battery/label.py', '--self-test']),
    ('NCG-battery bstats self-test', ['python3', '{root}/NCG-battery/bstats.py', '--self-test']),
    ('NCG-battery runreport self-test', ['python3', '{root}/NCG-battery/runreport.py', '--self-test']),
    ('NCG-battery noisepin self-test', ['python3', '{root}/NCG-battery/noisepin.py', '--self-test']),
    ('NCG-battery tickets self-test', ['python3', '{root}/NCG-battery/tickets.py', '--self-test']),
    ('NCG-battery utf8 self-test', ['python3', '{root}/NCG-battery/utf8.py', '--self-test']),
    ('NCG-fuzz gen self-test', ['python3', '{root}/NCG-fuzz/gen.py', '--self-test']),
    ('NCG-fuzz run self-test', ['python3', '{root}/NCG-fuzz/run.py', '--self-test']),
    ('NCG-scale gen self-test', ['python3', '{root}/NCG-scale/gen.py', '--self-test']),
    ('NCG-scale report self-test', ['python3', '{root}/NCG-scale/report.py', '--self-test']),
    ('obj-diff self-test', ['python3', '{root}/obj-diff.py', '--self-test']),
    ('one-shot self-test', ['python3', '{root}/one-shot.py', '--self-test']),
    ('perf-per-call self-test', ['python3', '{root}/perf-per-call.py', '--self-test']),
    ('plan-check self-test', ['python3', '{root}/plan-check.py', '--self-test']),
    ('pragma-calls self-test', ['python3', '{root}/pragma-calls.py', '--self-test']),
    ('pragma-census self-test', ['python3', '{root}/pragma-census.py', '--self-test']),
    ('pragma-map self-test', ['python3', '{root}/pragma-map.py', '--self-test']),
    ('prose-pass self-test', ['python3', '{root}/prose-pass.py', '--self-test']),
    ('rewrite-check self-test', ['python3', '{root}/rewrite-check.py', '--self-test']),
    ('rewrite-fold self-test', ['python3', '{root}/rewrite-fold.py', '--self-test']),
    ('row-core self-test', ['python3', '{root}/row-core.py', '--self-test']),
    ('rules-diff self-test', ['python3', '{root}/rules-diff.py', '--self-test']),
    ('session-limits self-test', ['python3', '{root}/session-limits.py', '--self-test']),
    ('spec-audit self-test', ['python3', '{root}/spec-audit.py', '--self-test']),
    ('src-attrib self-test', ['python3', '{root}/src-attrib.py', '--self-test']),
    ('stall-watch self-test', ['python3', '{root}/stall-watch.py', '--self-test']),
    ('ticky-diff self-test', ['python3', '{root}/ticky-diff.py', '--self-test']),
    ('tokdiff self-test', ['python3', '{root}/tokdiff.py', '--self-test']),
    ('workaround-cites self-test', ['python3', '{root}/workaround-cites.py', '--self-test']),
    ('pyflakes', ['bash', '-c',
                  'cd "{root}" && { python3 -m pyflakes --version >/dev/null 2>&1 || { echo "python3 -m pyflakes --version failed, so tools/*.py, tools/NCG-scale/*.py, tools/NCG-battery/*.py and tools/NCG-fuzz/*.py went unlinted"; exit 1; }; } && python3 -m pyflakes *.py NCG-scale/*.py NCG-battery/*.py NCG-fuzz/*.py']),
    ('shellcheck', ['bash', '-c',
                    'cd "{root}/.." && { command -v shellcheck >/dev/null || { echo "shellcheck is not on PATH (command -v shellcheck finds nothing), so the shell scripts went unlinted"; exit 1; }; } && files=$(git ls-files "*.sh") && if [ -z "$files" ]; then echo "no tracked shell script; nothing linted"; else shellcheck -S warning -f gcc $files; fi']),
    ('doc citations',          ['bash', '-c', DOCS % 'check-plan-citations.py']),
    ('doc refs',               ['bash', '-c', DOCS % 'check-doc-refs.py']),
    ('doc wrap',               ['bash', '-c', DOCS % 'check-doc-wrap.py']),
    ('doc examples',           ['bash', '-c', DOCS % 'check-doc-examples.py']),
    ('records validate',       ['python3', '{bin}/defect-cases.py', '{root}']),
    ('cases, ok direction',    ['python3', '{bin}/defect-run.py', '{root}']),
    ('cases, bug direction',   ['python3', '{bin}/defect-run.py', '--audit', '{root}']),
    ('source lint',            ['python3', '{bin}/defect-lint.py', '{root}']),
    # Four at once gave the serial verdicts, measured twice.
    ('selftest mutants',       ['python3', '{bin}/selftest-mutants.py', '-j', '4', '{root}']),
]

UNCOVERED = {
    'NCG-scale/run.sh': 'compiles the scaling probes with built GHCs, '
                        'minutes a pair of compilers; its two parts, '
                        'gen.py and report.py, have self-tests',
    'machine-busy.sh': 'the busy reading of orthotope micro-regime3\'s '
                       'drivers, run-evening.sh\'s alarm among them, two '
                       'reads of /proc/stat; no case of its own yet',
    'probe-pageflags.py': 'a probe of a live process\'s page frames '
                          'as root, an input to micro-regime3\'s '
                          'README run by hand',
}
