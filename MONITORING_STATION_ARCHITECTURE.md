# MonitoringStation Data Architecture

## Overview

The FDC Animation project has been refactored to use a `MonitoringStation`-based data architecture that provides:

1. **Efficient data loading**: Station data is cached to avoid reloading
2. **Station-centric organization**: Each station includes both attributes and streamflow data
3. **Lazy loading**: Streamflow data is only loaded when accessed
4. **Backward compatibility**: Existing scene code continues to work with minimal changes

## Key Classes

### `MonitoringStation`
The main data container representing a monitoring station.

```python
from assets import load_monitoring_station

# Load a station (data is cached automatically)
station = load_monitoring_station("08MH147")

# Access station attributes
print(f"Name: {station.name}")
print(f"Drainage Area: {station.drainage_area} km²")
print(f"Location: ({station.latitude}, {station.longitude})")

# Access streamflow data (lazy loaded)
streamflow = station.streamflow_data
flows = streamflow.flows  # numpy array of flow values
dates = streamflow.dates  # pandas DatetimeIndex
```

### `StreamflowData`
Simplified class focusing on flow computation methods.

```python
# Compute Flow Duration Curve
exceedance_probs, fdc_flows = streamflow.compute_fdc()

# Get flow percentiles
percentiles = streamflow.get_percentiles()
print(f"Q10: {percentiles['Q10']:.2f} m³/s")
```

## Visualization Components

Both `FDCPlot` and `TimeSeries` work with either `MonitoringStation` or `StreamflowData`:

```python
from assets import FDCPlot, TimeSeries, load_monitoring_station

# Load station
station = load_monitoring_station("08MH147")

# Create plots using station directly
fdc_plot = FDCPlot(station, width=6, height=4)
timeseries = TimeSeries(station, width=8, height=3)

# Or use streamflow data directly
streamflow = station.streamflow_data
fdc_plot = FDCPlot(streamflow, width=6, height=4)
```

## Data Caching

The system automatically caches loaded data to improve performance:

```python
# First load - reads from file
station1 = load_monitoring_station("08MH147")

# Second load - uses cached data (faster)
station2 = load_monitoring_station("08MH147")

# Clear cache if needed
from assets import clear_station_cache
clear_station_cache()
```

## File Structure

```
project_assets/data/
├── 08MH147.csv                          # Station streamflow data
├── HYSETS_watershed_properties.txt       # Station attributes
└── README.md                            # Data documentation
```

### Station Data Format
CSV files with columns:
- `Date`: Date in YYYY-MM-DD format
- `PARAM`: Parameter type (1=streamflow, 2=water level)
- `VALUE`: Flow value in m³/s

### Attributes Format
Semicolon-separated file with station metadata:
- `Official_ID`: Station identifier
- `Name`: Station name
- `Drainage_Area_km2`: Catchment drainage area
- `Centroid_Lat_deg_N`, `Centroid_Lon_deg_E`: Station coordinates
- Additional hydrological and geomorphological attributes

## Migration Guide

### Before (old approach):
```python
# Old way - loading data every time
streamflow_data = load_sample_streamflow("08MH147")
fdc_plot = FDCPlot(streamflow_data)
```

### After (new approach):
```python
# New way - station-based with caching
station = load_monitoring_station("08MH147")
fdc_plot = FDCPlot(station)  # Can pass station directly

# Or extract streamflow data if needed
streamflow_data = station.streamflow_data
fdc_plot = FDCPlot(streamflow_data)  # Still works
```

## Benefits

1. **Performance**: Data caching eliminates redundant file reads
2. **Organization**: Station attributes and data are logically grouped
3. **Flexibility**: Easy to switch between different stations
4. **Extensibility**: Easy to add new station types or data sources
5. **Maintainability**: Clear separation between data loading and visualization

## Scene Usage Examples

### Loading Multiple Stations for Comparison
```python
def demonstrate_regionalization(self):
    # Load donor basins
    donor1 = load_monitoring_station("08MH147")
    donor2 = load_monitoring_station("05BB001")  # Will use sample data if file missing
    donor3 = load_monitoring_station("01AD002")  # Will use sample data if file missing
    
    # Create FDC plots for comparison
    fdc1 = FDCPlot(donor1, width=4, height=3)
    fdc2 = FDCPlot(donor2, width=4, height=3)
    fdc3 = FDCPlot(donor3, width=4, height=3)
    
    # Arrange plots
    plots = VGroup(fdc1, fdc2, fdc3).arrange(RIGHT, buff=0.5)
```

### Station Information Display
```python
def show_station_info(self):
    station = load_monitoring_station("08MH147")
    info = station.get_station_info()
    
    # Create information display
    info_text = VGroup()
    for key, value in info.items():
        line = Text(f"{key}: {value}", font_size=20)
        info_text.add(line)
    
    info_text.arrange(DOWN, aligned_edge=LEFT)
    self.play(Write(info_text))
```

## Error Handling

The system gracefully handles missing data:

- **Missing station files**: Creates synthetic sample data
- **Missing attributes**: Uses default values
- **Invalid data**: Logs warnings and continues with available data

## Future Extensions

This architecture supports easy extension for:

1. **Real-time data**: API integration for live streamflow data
2. **Multiple data sources**: USGS, Environment Canada, etc.
3. **Quality flags**: Data quality indicators and filtering
4. **Metadata**: Extended station information and data provenance