# AI Traffic Analysis Module

This folder is the workspace for Yassine's AI and traffic-analysis work.

## Responsibilities

Keep the AI module independent from the VPN core so it can be developed and tested separately.

Planned work includes:

- Synthetic traffic generation and dataset preparation.
- Feature extraction from synthetic traffic records.
- Traffic classification and model evaluation.
- Evaluation graphs and reports.
- Traffic-padding and smoothing experiments, coordinated with the VPN core.
- AI-analysis integration with the dashboard.

## Shared traffic-record interface

Coordinate with the VPN-core work before changing the shared format. The agreed record fields are:

- `timestamp`
- `size`
- `direction`
- `flow_id`
- `label`

Use CSV for dataset exchange unless the team agrees on another format.

## Development guidelines

- Use synthetic traffic in the isolated local lab.
- Keep functions small, readable, and documented.
- Add tests for feature extraction, dataset handling, and model behavior.
- Document dependencies and how to run the module.
- Avoid changing files outside `vpn_core/ai/` without coordinating with the VPN-core owner.

The goal is to make this module straightforward to integrate with the existing VPN implementation and dashboards.
