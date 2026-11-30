# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]


## [0.2.0] - 2026-11-30

### Added

- Recognize simple single-line quoted package descriptions in `Cargo.toml`, contributed by [@kalidatuna](https://github.com/kalidatuna) in [#4](https://github.com/LittleCurry/oss-doctor/pull/4).


## [0.1.0] - 2026-11-27

### Fixed

- Use an Ubuntu runner with Python 3.9 support and explicit UTF-8 in Windows tests.
- Fall back to ASCII status markers on terminals that cannot encode Unicode.

### Added

- Fourteen weighted repository health checks with actionable recommendations.
- Console, JSON, Markdown, standalone HTML, and local SVG badge output.
- `fix` command for non-destructive community-health file scaffolding.
- Minimum-score CI enforcement and a reusable GitHub Action.
- Zero-dependency Python 3.9+ package and comprehensive unit tests.
