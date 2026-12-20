# Guidance v3: host parity verification

This is a work-in-progress record for the existing Lab and Better Call Bliss
hosts and their Last.fm, ListenBrainz and Library Signals providers. Passing
individual checks here does not establish full end-to-end release parity.

## Released-format regression checks

On 2026-12-20, Lab's `feature/guidance-spi-v3` commit `af8baac` added exact
selection-log and combined-provider summary fixtures captured by executing the
released `main` implementation (`fa650bd`, Lab 0.11.10). The four existing
selection-formatting helpers were also checked to be source-identical between
that baseline and the feature branch. The Lab
[validation workflow](https://github.com/chrober/lms-blissmixer-lab/actions/runs/50595570027)
passed, including its Perl regression suite.

Better Call Bliss commit `afeba1e` added a full preview-result log fixture
captured by executing released `main` (`652f857`, Better Call Bliss 0.22.22). Its
[CI run](https://github.com/chrober/lms-better-call-bliss/actions/runs/50595803199)
passed. The log fixture covers a result with Last.fm artist and play-count
contributions; it is not an exhaustive comparison of all result types.

Commit `448c356` fixes a separate presentation regression: if a provider's
explanation or channel label lacks a translation, retain the readable existing
rationale or label rather than replacing it with an internal identifier.
Localized provider-owned explanations remain supported.

At ListenBrainz Lyrion provider commit `dea54f2`, the 14 Perl contract tests,
two JavaScript settings tests and six Python packaging tests also passed
locally. Its release workflow contains these tests but does not run on ordinary
feature-branch pushes. Library Signals' provider
[test workflow](https://github.com/chrober/lms-guidance-library-signals/actions/runs/50459260942)
passed at `fc8b938`. These tests do not replace a real native-provider lookup.
The current native host commits also passed their respective suites:
[optimizer `0a13d9c`](https://github.com/chrober/bliss-playlist-optimizer/actions/runs/50345905991)
and [mixer `057b1ee`](https://github.com/chrober/bliss-mixer/actions/runs/50345728366).

## Existing Pi evidence

Read-only inspection on 2026-12-20 found:

- Preview `preview-1797681553-webs5tmba` completed on 2026-12-19, with all
  three providers returning and having signals accepted. Its eight additions
  included Last.fm, ListenBrainz artist and Library Signals contributions.
- A Lab DSTM request on 2026-12-20 used the Christmas virtual library and
  reported Library Signals and ListenBrainz artist guidance. Its log used the
  established source-labelled selection format.
- Several earlier Lab requests logged failed ListenBrainz similar-track
  lookups while continuing to mix. The warning-level messages do not establish
  their cause; they do not prove track-guidance parity.

The Lab `Plugin.pm` on the Pi matched the feature checkout at the time of this
inspection. Better Call Bliss's `GuidanceReporting.pm` did not match the new
local fix; the fix was not deployed or live-tested as part of this check.
Inspect exact installed and running revisions again before further tests.

## Still to verify

- Compare representative selection and score behavior, provider settings,
  disabled providers and hard constraints with released hosts; log fixtures
  alone do not prove equivalent decisions.
- Exercise an actual Bliss me there route with the coordinated v3 installation,
  including its library and repeat-window restrictions and result reporting.
- Investigate the ListenBrainz track-lookup failures with suitable diagnostic
  evidence; verify a successful track contribution, not just artist guidance.
- Deploy the latest relevant commits only with authorization, then compare the
  resulting live output and behavior. Preserve the existing Pi test setup and
  the user's settings and queues.
