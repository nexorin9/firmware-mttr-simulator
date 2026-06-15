# Firmware Incompatibility Response Latency Simulator

## Product Intent

Designed for hospital IT departments, using SimPy discrete-event simulation to quantify MTTR (Mean Time to Repair) distributions in firmware incompatibility scenarios, helping IT staff justify budget requests to the hospital director for additional staffing.

## Target Roles

- IT Department (Operations Engineer / Director)
- Hospital Director / Deputy Director (Budget Approval)

## Trigger Scenario

During monthly security meetings or after receiving firmware update announcements from device vendors, input SLA parameters and output an MTTR heatmap.

## Key Differentiators

- **SimPy Four-Stage DAG**: RELEASED → COMPAT_ASSESS → DRIVER_ADAPT → LIVE
- **Queuing Theory M/M/c Model**: IT engineer resource allocation

## Installation → Configuration → Usage → Acceptance Loop

### Installation

```bash
pip install -r requirements.txt
```

### Configuration

Edit `config.yaml`:

```yaml
n_servers: 2
sla_days: 5
arrival_rate: 0.3
service_rate: 0.2
```

Or copy `.env.example` to `.env` and configure environment variables.

### Usage

```bash
# Single simulation run
python -m firmware_mttr_simulator.cli simulate --config config.yaml --events data/sample_events.json --runs 10

# Batch simulation
python -m firmware_mttr_simulator.cli simulate --config config.yaml --events data/sample_events.json --runs 100 --output results/

# List available scenarios
python -m firmware_mttr_simulator.cli list-scenarios --config config.yaml

# API server
python -m firmware_mttr_simulator.api
```

### Acceptance

After running, check `results/<run_id>_summary.json` and `results/<run_id>_heatmap.html`:
- MTTR P50 / P90 / P99 values exist
- Heatmap HTML opens in browser
- Penetration rate is calculable

## Tech Stack

- Python 3.11 + SimPy (Discrete Event Simulation)
- Plotly (Heatmap Visualization)
- FastAPI (REST API, optional)
- Click (CLI)

## Project Structure

```
firmware-mttr-simulator/
├── src/firmware_mttr_simulator/
│   ├── config/     # YAML loader
│   ├── data/       # Event generator
│   ├── engine/     # SimPy simulation engine + M/M/c queuing theory
│   ├── output/     # Report generation + heatmap
│   ├── cli/        # Click command line
│   └── api/        # FastAPI endpoints
├── tests/
│   ├── unit/
│   └── integration/
├── data/           # Synthetic sample data
├── results/        # Simulation output
├── config.yaml
├── requirements.txt
└── README.md
```

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
