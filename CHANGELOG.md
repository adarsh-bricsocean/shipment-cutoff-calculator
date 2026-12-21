# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `ShipmentSchedule.warnings()`: sanity checks that flag likely
  data-entry errors (gate closing not after gate open, VGM or SI
  cut-off after gate closing). Warnings are shown by the CLI table
  output and included as `warnings` in the JSON output.

## [0.1.0] - 2026-12-19

### Added
- `ShipmentSchedule` with SI, gate open/closing, document and VGM cut-offs.
- Status assessment: `ok`, `warning_48h`, `warning_24h`, `overdue`.
- Draft B/L ceiling defined as the SI cut-off.
- `shipment-cutoffs` CLI with table and JSON output.
- Timezone-aware ISO-8601 parsing; naive datetimes are rejected.
