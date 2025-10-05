# Streaming TimeSeries Documentation

## Overview

The enhanced `TimeSeries` class now supports streaming animation where data points flow in from the right side of the plot, maintaining a rolling window of approximately 50 points (configurable) at any time. This creates a dynamic visualization effect similar to real-time monitoring displays.

## Key Features

- **Rolling Window**: Maintains a fixed number of visible points (default: 50)
- **Left-to-Right Flow**: New points appear on the right, older points shift left and disappear
- **Smooth Animation**: Points stream in continuously or step-by-step
- **Performance Optimized**: Only renders visible points for better performance
- **Flexible Configuration**: Adjustable window size and animation timing

## Basic Usage

### Creating a Streaming TimeSeries

```python
from assets import TimeSeries, load_monitoring_station

# Load station data
station = load_monitoring_station("08MH147")

# Create streaming time series with custom window size
streaming_ts = TimeSeries(
    station,                    # Data source (MonitoringStation or StreamflowData)
    width=10,                   # Plot width
    height=4,                   # Plot height
    window_size=50              # Number of points to show (default: 50)
)
```

### Animation Methods

#### Method 1: Continuous Streaming Animation
```python
class MyScene(Scene):
    def construct(self):
        # Create the plot
        streaming_ts = TimeSeries(station, window_size=40)
        self.add(streaming_ts.axes, streaming_ts.x_label, streaming_ts.y_label)
        
        # Start continuous streaming for 10 seconds
        streaming_ts.create_streaming_animation(self, run_time=10)
```

#### Method 2: Step-by-Step Animation
```python
class MyScene(Scene):
    def construct(self):
        streaming_ts = TimeSeries(station, window_size=40)
        self.add(streaming_ts.axes, streaming_ts.x_label, streaming_ts.y_label)
        
        # Add points one by one with 0.1 second delay
        streaming_ts.animate_step_by_step(self, num_points=80, delay=0.1)
```

#### Method 3: Manual Control
```python
class MyScene(Scene):
    def construct(self):
        streaming_ts = TimeSeries(station, window_size=40)
        self.add(streaming_ts.axes, streaming_ts.x_label, streaming_ts.y_label)
        
        # Manually add points with custom logic
        for i in range(100):
            streaming_ts.update_streaming_curve()
            if i % 10 == 0:  # Pause every 10 points
                self.wait(0.5)
            else:
                self.wait(0.05)
```

## Configuration Options

### Constructor Parameters

- `data_source`: `MonitoringStation` or `StreamflowData` object
- `width`: Plot width in Manim units (default: 8)
- `height`: Plot height in Manim units (default: 3)
- `window_size`: Number of points to display simultaneously (default: 50)

### Animation Parameters

- `run_time`: Duration of continuous streaming animation (seconds)
- `num_points`: Number of points to add in step-by-step mode
- `delay`: Time between points in step-by-step mode (seconds)

## Core Methods

### `update_streaming_curve()`
Adds the next data point and updates the visualization. This is the core method that:
1. Gets the next data point from the source
2. Adds it to the right side of the plot (x = window_size - 1)
3. Shifts all existing points one position left
4. Removes points that have moved off the left edge
5. Redraws the curve with the updated points

### `reset_stream()`
Resets the streaming animation to start from the beginning:
```python
streaming_ts.reset_stream()  # Clear all points and restart from index 0
```

### `get_streaming_info()`
Returns current streaming state information:
```python
info = streaming_ts.get_streaming_info()
print(f"Current index: {info['current_index']}")
print(f"Visible points: {info['visible_points']}")
print(f"Progress: {info['progress_percent']:.1f}%")
```

## Coordinate System

The streaming TimeSeries uses a fixed coordinate system:
- **X-axis**: Always ranges from 0 to `window_size`
- **Y-axis**: Scaled to fit the full range of the data
- **New points**: Always appear at x = `window_size - 1` (rightmost position)
- **Point movement**: Each update shifts points left by 1 unit
- **Removal**: Points are removed when x < 0 (off the left edge)

## Performance Considerations

### Optimal Window Sizes
- **Small datasets (<1000 points)**: window_size = 30-50
- **Large datasets (>1000 points)**: window_size = 50-100
- **Real-time applications**: window_size = 20-40

### Memory Management
The class automatically manages memory by:
- Only storing points currently visible in the window
- Removing points that have scrolled off the left edge
- Using efficient numpy operations for point management

### Animation Performance
- Continuous streaming: Suitable for longer sequences (5-20 seconds)
- Step-by-step: Better for shorter, more controlled animations
- Manual control: Most flexible, allows custom pacing and interaction

## Example Scenes

### Basic Streaming Demo
```python
class BasicStreamingDemo(Scene):
    def construct(self):
        # Title
        title = Text("Streamflow Monitoring", font_size=32)
        title.to_edge(UP)
        
        # Create streaming plot
        station = load_monitoring_station("08MH147")
        stream_plot = TimeSeries(station, width=12, height=4, window_size=60)
        
        # Setup
        self.play(Write(title))
        self.play(Create(stream_plot.axes))
        self.play(Write(stream_plot.x_label), Write(stream_plot.y_label))
        
        # Stream data
        stream_plot.create_streaming_animation(self, run_time=8)
        
        # Show final state
        self.wait(2)
```

### Comparison with Static Plot
```python
class StreamingVsStatic(Scene):
    def construct(self):
        # Create both types
        station = load_monitoring_station("08MH147")
        
        # Static plot (traditional)
        static_ts = TimeSeries(station, width=5, height=3)
        static_ts.to_corner(UL)
        
        # Streaming plot
        streaming_ts = TimeSeries(station, width=5, height=3, window_size=40)
        streaming_ts.to_corner(UR)
        
        # Show static first
        self.play(Create(static_ts))
        self.wait(1)
        
        # Then animate streaming
        self.play(Create(streaming_ts.axes))
        streaming_ts.animate_step_by_step(self, num_points=60, delay=0.1)
```

## Advanced Usage

### Custom Data Processing
```python
# Process data before streaming
station = load_monitoring_station("08MH147")
data = station.streamflow_data

# Apply smoothing or filtering
filtered_flows = scipy.signal.savgol_filter(data.flows, 7, 2)

# Create modified StreamflowData
modified_df = pd.DataFrame({
    'Date': data.dates,
    'flow': filtered_flows
})
modified_data = StreamflowData(modified_df)

# Use in streaming plot
streaming_ts = TimeSeries(modified_data, window_size=30)
```

### Multiple Streaming Plots
```python
# Compare multiple stations
stations = ["08MH147", "05BB001", "01AD002"]
plots = []

for i, station_id in enumerate(stations):
    station = load_monitoring_station(station_id)
    plot = TimeSeries(station, width=4, height=2, window_size=30)
    plot.shift(DOWN * i * 2.5)
    plots.append(plot)

# Animate all simultaneously
for plot in plots:
    plot.create_streaming_animation(self, run_time=6)
```

## Integration with Existing Code

The streaming TimeSeries is backward compatible with existing code:

```python
# Old usage still works
station = load_monitoring_station("08MH147")
timeseries = TimeSeries(station)  # Creates static plot by default

# New streaming usage
streaming_ts = TimeSeries(station, window_size=50)
streaming_ts.create_streaming_animation(scene, run_time=8)
```

## Troubleshooting

### Common Issues

1. **No points appearing**: Check that data is available in the station/StreamflowData
2. **Animation too fast/slow**: Adjust `run_time` or `delay` parameters
3. **Poor performance**: Reduce `window_size` or use step-by-step animation
4. **Coordinate issues**: Ensure Y-axis range accommodates your data range

### Debugging
```python
# Check streaming state
info = streaming_ts.get_streaming_info()
print("Streaming info:", info)

# Verify data availability
print("Data points available:", len(streaming_ts.data.flows))
print("Current window contents:", len(streaming_ts.visible_points))
```