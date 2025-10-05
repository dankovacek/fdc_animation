# Example streamflow data for demonstrations

This directory contains sample datasets for FDC animations.

## Data Sources

- `sample_flows.csv`: Synthetic streamflow data generated in `assets.py`
- `usgs_example.csv`: Placeholder for real USGS streamflow data
- `basin_characteristics.csv`: Sample basin properties for regionalization

## Data Format

Streamflow data files should follow this format:
```csv
date,flow_cms,quality_code
2010-01-01,45.2,A
2010-01-02,42.1,A
...
```

Where:
- `date`: YYYY-MM-DD format
- `flow_cms`: Flow in cubic meters per second
- `quality_code`: Data quality indicator (A=Approved, P=Provisional)

## Usage in Code

```python
from assets import StreamflowData
import pandas as pd

# Load data
df = pd.read_csv("assets/data/sample_flows.csv")
data = StreamflowData(df['flow_cms'], pd.to_datetime(df['date']))

# Compute FDC
exceedance_probs, flows = data.compute_fdc()
```

## Adding Real Data

To use real WSC data:
1. Download from WSC (https://wateroffice.ec.gc.ca/mainmenu/historical_data_index_e.html)
2. Save as CSV in this directory
3. Update `load_usgs_data()` function in `assets.py`