#!/usr/bin/env python3
"""
Example script showing how to use the new MonitoringStation class.

This demonstrates the improved data organization where:
1. Each MonitoringStation loads its own attributes and streamflow data
2. Data is cached to avoid reloading
3. Multiple stations can be easily compared
"""

import sys
from pathlib import Path

# Add current directory to path to import assets
sys.path.append(str(Path(__file__).parent))

from assets import MonitoringStation, load_monitoring_station, clear_station_cache

def main():
    print("=== MonitoringStation Class Demonstration ===\n")
    
    # Example 1: Load a single monitoring station
    print("1. Loading single monitoring station:")
    station = load_monitoring_station("08MH147")
    
    print(f"Station ID: {station.station_id}")
    print(f"Station Name: {station.name}")
    print(f"Drainage Area: {station.drainage_area} km²")
    print(f"Latitude: {station.latitude}")
    print(f"Longitude: {station.longitude}")
    print()
    
    # Example 2: Access streamflow data (lazy loading)
    print("2. Accessing streamflow data:")
    streamflow = station.streamflow_data
    if streamflow:
        print(f"Data available: {len(streamflow.flows)} days")
        print(f"Date range: {streamflow.dates[0]} to {streamflow.dates[-1]}")
        print(f"Mean flow: {streamflow.flows.mean():.2f} m³/s")
        print(f"Max flow: {streamflow.flows.max():.2f} m³/s")
        print(f"Min flow: {streamflow.flows.min():.2f} m³/s")
    else:
        print("No streamflow data available")
    print()
    
    # Example 3: Compute FDC
    print("3. Computing Flow Duration Curve:")
    if streamflow:
        exceedance_probs, fdc_flows = streamflow.compute_fdc()
        percentiles = streamflow.get_percentiles()
        
        print("Key flow percentiles:")
        for perc, flow in percentiles.items():
            print(f"  {perc}: {flow:.2f} m³/s")
    print()
    
    # Example 4: Station information summary
    print("4. Station information summary:")
    info = station.get_station_info()
    for key, value in info.items():
        print(f"  {key}: {value}")
    print()
    
    # Example 5: Load multiple stations (demonstrating caching)
    print("5. Loading multiple stations (demonstrating caching):")
    
    # First load - data gets cached
    print("First load of station 08MH147:")
    station1 = load_monitoring_station("08MH147")
    print(f"  Loaded: {station1.station_id}")
    
    # Second load - uses cached data
    print("Second load of same station (should be faster due to caching):")
    station2 = load_monitoring_station("08MH147")
    print(f"  Loaded: {station2.station_id}")
    print(f"  Same object? {station1.streamflow_data is station2.streamflow_data}")
    
    # Load a different station (for comparison)
    print("Load a non-existent station (will create sample data):")
    station3 = load_monitoring_station("TEST001")
    print(f"  Loaded: {station3.station_id}")
    print(f"  Uses sample data: {station3.streamflow_data is not None}")
    print()
    
    # Example 6: Clear cache
    print("6. Cache management:")
    print("Clearing station cache...")
    clear_station_cache()
    print("Cache cleared.")

if __name__ == "__main__":
    main()