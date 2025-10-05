"""
Shared assets, data structures, and reusable components for FDC animations.

This module provides:
- Color palette and styling constants
- Data loading and processing utilities  
- Common visualization components
- Mathematical utilities for hydrology calculations
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from manim import (Axes, VGroup, Text, MathTex, SurroundingRectangle, FadeOut, Write, Tex, 
                   DashedLine, VMobject, ReplacementTransform, DEGREES, UP, DOWN, LEFT, RIGHT, DL, UR, UL, DR, 
                   LogBase, WHITE, Dot, Transform, Create, DecimalNumber, ORIGIN, ValueTracker, Rectangle,
                   Circumscribe, Indicate, Arrow, Scene)
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union
import requests
import json

# ============================================================================
# PROJECT CONFIGURATION
# ============================================================================

# Color palette from functional requirements
COLORS = {
    "primary": "#1f77b4",     # Blue
    "accent": "#ff7f0e",      # Orange  
    "neutral": "#B9B9B9",     # Gray
    "success": "#2ca02c",     # Green
    "warning": "#d62728",     # Red
    "water": "#4682b4",       # Steel blue for water/flow
    "earth": "#8B4513",       # Saddle brown for terrain
    "background": "#f8f9fa",  # Light gray background
}

# Animation constants
ANIMATION_CONFIG = {
    "frame_rate": 30,
    "resolution": (1920, 1080),
    "background_color": WHITE,
    "text_font": "Arial",  # Use system font instead of LaTeX font
    "mono_font": "Courier New",
}

# FDC computation configuration
FDC_CONFIG = {
    "default_exceedance_range": (0.0, 100.0),  # Min and max exceedance probabilities (%)
    "default_n_points": 200,                    # Number of points in default FDC
    "log_epsilon": 1e-6,                        # Minimum value for log operations
    "default_pmf_bins": 8,                      # Default number of bins for PMF plots
}

# Data directories
DATA_DIR = Path(__file__).parent / "project_assets" / "data"
FONTS_DIR = Path(__file__).parent / "project_assets" / "fonts"

def get_default_exceedance_probabilities() -> np.ndarray:
    """Get the default exceedance probability array for FDC computations."""
    min_p, max_p = FDC_CONFIG["default_exceedance_range"]
    n_points = FDC_CONFIG["default_n_points"]
    return np.linspace(min_p, max_p, n_points)

def get_default_pmf_bins() -> int:
    """Get the default number of bins for PMF plots."""
    return FDC_CONFIG["default_pmf_bins"]

def set_exceedance_range(min_p: float, max_p: float, n_points: int = None) -> None:
    """
    Set the global exceedance probability range for all FDC and PMF computations.
    
    Args:
        min_p: Minimum exceedance probability (%)
        max_p: Maximum exceedance probability (%)
        n_points: Number of points (optional, keeps current if None)
    """
    FDC_CONFIG["default_exceedance_range"] = (min_p, max_p)
    if n_points is not None:
        FDC_CONFIG["default_n_points"] = n_points

def set_pmf_bins(n_bins: int) -> None:
    """Set the default number of bins for PMF plots."""
    FDC_CONFIG["default_pmf_bins"] = n_bins

# ============================================================================
# DATA UTILITIES
# ============================================================================

# Global cache for station data to avoid reloading
_STATION_CACHE = {}
_ATTRIBUTES_CACHE = None

# Standardized epsilon for log operations to avoid log(0) (now in FDC_CONFIG)
LOG_EPSILON = FDC_CONFIG["log_epsilon"]

def _load_all_catchment_attributes() -> Dict[str, Dict[str, Union[str, float]]]:
    """Load all catchment attributes once and cache them."""
    global _ATTRIBUTES_CACHE
    if _ATTRIBUTES_CACHE is None:
        attr_file = DATA_DIR / "HYSETS_watershed_properties.txt"
        if not attr_file.exists():
            print(f"Warning: Catchment attributes file not found: {attr_file}")
            _ATTRIBUTES_CACHE = {}
        else:
            try:
                df = pd.read_csv(attr_file, sep=';')
                _ATTRIBUTES_CACHE = df.set_index('Official_ID').to_dict(orient='index')
            except Exception as e:
                print(f"Warning: Could not load catchment attributes: {e}")
                _ATTRIBUTES_CACHE = {}
    return _ATTRIBUTES_CACHE


class StreamflowData:
    """Container for streamflow data with hydrology-specific methods."""
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with flow data.
        
        Args:
            df: DataFrame with flow data
        """
        self.flows = df['flow'].values
        if 'UAR' in df.columns:
            self.uar = df['UAR'].values
        else:
            self.uar = None
        self.dates = df['Date'].values

        if len(self.flows) != len(self.dates):
            raise ValueError("Flow and date arrays must have same length")
    

    def compute_fdc(self, exceedance_probs: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute Flow Duration Curve using Weibull plotting position formula.
        
        Args:
            exceedance_probs: Exceedance probabilities (0-100%). Default: 0.01 to 99.99%
        
        Returns:
            Tuple of (exceedance_probabilities, flows)
        """
        if exceedance_probs is None:
            exceedance_probs = get_default_exceedance_probabilities()
        
        # Use UAR if available, otherwise use flows
        data_array = self.uar if self.uar is not None else self.flows
        
        # Remove any None values that might exist
        valid_data = data_array[data_array != None]
        if len(valid_data) == 0:
            raise ValueError("No valid flow data available for FDC computation")
        
        # Sort flows in descending order (highest to lowest)
        sorted_flows = np.sort(valid_data)[::-1]
        
        # Compute ranks and empirical exceedance probabilities using Weibull formula
        ranks = np.arange(1, len(sorted_flows) + 1)
        emp_exceedance = 100 * ranks / (len(sorted_flows) + 1)
        
        # Interpolate to desired exceedance probabilities
        fdc_values = np.interp(exceedance_probs, emp_exceedance, sorted_flows)
        
        return exceedance_probs, fdc_values
    
    def get_percentiles(self) -> Dict[str, float]:
        """Get common flow percentiles (Q10, Q50, Q90, etc.)."""
        percentiles = [5, 10, 25, 50, 75, 90, 95]
        values = np.percentile(self.flows, 100 - np.array(percentiles))
        return {f"Q{p}": val for p, val in zip(percentiles, values)}


class MonitoringStation:
    """Monitoring station with cached data loading and station attributes."""
    
    def __init__(self, station_id: str):
        """
        Initialize monitoring station with cached data loading.
        
        Args:
            station_id: Station identifier (e.g., "05BB001")
        """
        self.station_id = station_id
        
        # Load station attributes
        all_attributes = _load_all_catchment_attributes()
        self.attributes = all_attributes.get(station_id, {})
        
        # Station properties (with defaults if not found)
        self.name = self.attributes.get("Name", f"Station {station_id}")
        self.drainage_area = self.attributes.get("Drainage_Area_km2", None)
        self.latitude = self.attributes.get("Lat_deg_N", None)
        self.longitude = self.attributes.get("Lon_deg_E", None)
        self.elevation = self.attributes.get("Elevation_m", None)
        
        # Initialize streamflow data as None (lazy loading)
        self._streamflow_data = None
    
    @property
    def streamflow_data(self) -> Optional[StreamflowData]:
        """Lazy loading of streamflow data with caching."""
        if self._streamflow_data is None:
            self._load_streamflow_data()
        return self._streamflow_data
    
    def _load_streamflow_data(self) -> None:
        """Load streamflow data from file with caching."""
        # Check global cache first
        if self.station_id in _STATION_CACHE:
            self._streamflow_data = _STATION_CACHE[self.station_id]
            return
        
        # Load from file
        try:
            param = 1  # streamflow data, 2=water level
            fpath = DATA_DIR / f"{self.station_id}.csv"
            
            if not fpath.exists():
                print(f"Warning: Data file not found for station {self.station_id}: {fpath}")
                # Create sample data as fallback
                self._streamflow_data = self._create_sample_data()
                return
            
            df = pd.read_csv(fpath, header=1, parse_dates=['Date'])
            df = df.sort_values('Date')
            df = df[df['PARAM'] == param].copy()
            df.dropna(subset=['Value'], inplace=True)
            
            # Clean and process data
            df.rename(columns={'Value': 'flow'}, inplace=True)
            # clip the flows to 1e-4 to avoid log(0)
            df['flow'] = np.clip(df['flow'].values, 1e-4, None)
            df['UAR'] = 1000 * df['flow'] / self.drainage_area
            
            if df.empty:
                print(f"Warning: No streamflow data found for station {self.station_id}")
                self._streamflow_data = self._create_sample_data()
                return
            
            # Create StreamflowData object
            self._streamflow_data = StreamflowData(df)
            
            # Cache the result
            _STATION_CACHE[self.station_id] = self._streamflow_data
            
        except Exception as e:
            print(f"Error loading data for station {self.station_id}: {e}")
            self._streamflow_data = self._create_sample_data()
    
    def _create_sample_data(self, n_years: int = 3) -> StreamflowData:
        """Create sample streamflow data for demonstration purposes."""
        np.random.seed(hash(self.station_id) % 2**32)  # Consistent seed per station
        
        n_days = n_years * 365
        dates = pd.date_range("2020-01-01", periods=n_days, freq="D")
        
        # Generate synthetic streamflow with seasonal pattern
        t = np.arange(n_days)
        seasonal = 50 + 30 * np.sin(2 * np.pi * t / 365.25)
        noise = np.random.lognormal(0, 0.3, n_days)
        base_flow = self.drainage_area / 100 if self.drainage_area else 10
        
        flows = (seasonal + base_flow) * noise
        
        # Calculate UAR (use default drainage area if None)
        drainage_area = self.drainage_area if self.drainage_area is not None else 1000  # km2
        uar = 1000 * flows / drainage_area
        
        # Create DataFrame for StreamflowData
        df = pd.DataFrame({
            'Date': dates,
            'flow': flows,
            'UAR': uar
        })        
        return StreamflowData(df)
    
    def get_station_info(self) -> Dict[str, Union[str, float]]:
        """Get formatted station information."""
        return {
            "station_id": self.station_id,
            "name": self.name,
            "drainage_area_km2": self.drainage_area,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "elevation_m": self.elevation,
            "data_available": self.streamflow_data is not None,
            "record_length_days": len(self.streamflow_data.flows) if self.streamflow_data else 0
        }
    
    def compute_fdc(self, exceedance_probs: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute Flow Duration Curve using Weibull plotting position formula.
        
        Args:
            exceedance_probs: Exceedance probabilities (0-100%). Default: 0.0 to 100.0%

        Returns:
            Tuple of (exceedance_probabilities, flows)
        """
        if exceedance_probs is None:
            exceedance_probs = get_default_exceedance_probabilities()

        # Get streamflow data
        if self.streamflow_data is None:
            raise ValueError("No streamflow data available")
            
        # Use UAR if available, otherwise use flows
        if self.streamflow_data.uar is not None:
            data_array = self.streamflow_data.uar
        else:
            data_array = self.streamflow_data.flows
        
        # Sort flows in descending order (highest to lowest)
        sorted_flows = np.sort(data_array)[::-1]
        
        # Compute ranks and empirical exceedance probabilities using Weibull formula
        ranks = np.arange(1, len(sorted_flows) + 1)
        emp_exceedance = 100 * ranks / (len(sorted_flows) + 1)
        
        # Interpolate to desired exceedance probabilities
        fdc_flows = np.interp(exceedance_probs, emp_exceedance, sorted_flows)
        
        return exceedance_probs, fdc_flows
    
    def get_percentiles(self) -> Dict[str, float]:
        """Get common flow percentiles (Q10, Q50, Q90, etc.)."""
        percentiles = [5, 10, 25, 50, 75, 90, 95]
        values = np.percentile(self.flows, 100 - np.array(percentiles))
        return {f"Q{p}": val for p, val in zip(percentiles, values)}


class TimeSeries(VGroup):
    """Time series plot component with streaming animation for streamflow data."""
    
    def __init__(
        self,
        data_source: Union[StreamflowData, MonitoringStation],
        width: float = 7,
        height: float = 3,
        ws: int = 50, # window size (number of points visible)
        mode: str = "flow",  # "flow", "uar", or "uar_log"
        **kwargs
    ):
        super().__init__(**kwargs)
        
        # Set mode and data usage
        self.mode = mode
        self._use_uar_data = mode in ["uar", "uar_log"]
        self._use_log_scale = mode == "uar_log"
        
        # Extract StreamflowData from MonitoringStation if needed
        if isinstance(data_source, MonitoringStation):
            self.station = data_source
            self.data = data_source.streamflow_data
        else:
            self.station = None
            self.data = data_source
        
        if self.data is None:
            raise ValueError("No streamflow data available")
        
        # Streaming configuration
        self.current_index = 0  # Current position in the data
        self.width, self.height = width, height
        self.ws = ws
        self.axis_config = {
            "color": WHITE, "font_size": 24, 
            "decimal_number_config": {"num_decimal_places": 0},
            "include_tip": False,
            "include_numbers": True,
        }

        # Create axes based on mode
        x_range = [0, ws, max(1, ws // 5)]  # Ensure step size is at least 1
        y_axis_config = self.axis_config.copy()
        if self.mode == "flow":
            # Standard flow axes
            flow_steps = round(np.max(self.data.flows[:ws]) / 6)
            y_range = [1e-4, np.max(self.data.flows[:ws]) * 1.1, flow_steps]
        elif self.mode == "uar":
            # UAR linear scale
            uar_data = np.clip(self.data.uar, 1e-3, None)
            uar_max = np.nanmax(uar_data[:ws])
            uar_steps = round(uar_max / 6)
            y_range = [0, uar_max * 1.1, uar_steps]
        elif self.mode == "uar_log":
            # UAR log scale
            uar_data = np.clip(self.data.uar, 1e-3, None)
            y_range = [1, 3, 0.25]  # Log range
            y_axis_config["scaling"] = LogBase(10)
            y_axis_config["decimal_number_config"] = {"num_decimal_places": 1}
        
        self.axes = Axes(
            x_range=x_range,
            y_range=y_range,
            x_length=width,
            y_length=height,
            tips=False,
            axis_config=self.axis_config,
            x_axis_config={"include_tip": False, "decimal_number_config": {"num_decimal_places": 0}},
            y_axis_config=y_axis_config if self._use_log_scale else {},
        ).move_to(ORIGIN).shift(UP * 0.5)
        
        # Store y_range for compatibility with other components
        self.y_range = self.axes.y_range
                
        # Initialize empty curve
        self.curve = VMobject(color=COLORS["water"])
        self.visible_points = []  # Store currently visible points
        

        # Labels using proper axis methods
        self.x_label = self.axes.get_x_axis_label(
            Tex("Time [days]").scale(0.75),
            edge=DOWN,
            direction=DOWN,
            buff=0.2,
            )
        
        # Y-label depends on mode
        if self.mode == "flow":
            y_label_text = "Flow [$m^3/s$]"
        elif self.mode in ["uar", "uar_log"]:
            y_label_text = "UAR $[L/s/\\text{km}^2]$"
            
        self.y_label = self.axes.get_y_axis_label(
            Tex(y_label_text).scale(0.75).rotate(90 * DEGREES),
            edge=LEFT,
            direction=LEFT,
            buff=0.2,
        )
        self.add(self.axes, self.curve, self.x_label, self.y_label)
   

    def get_next_point(self) -> Optional[Tuple[float, float]]:
        """Get the next data point to stream in sequentially from t=0 to t+n."""
        # Use appropriate data array length based on mode
        if self._use_uar_data and self.data.uar is not None:
            data_length = len(self.data.uar)
        else:
            data_length = len(self.data.flows)
        
        if self.current_index < data_length and self.current_index < self.ws:
            # X coordinate is sequential: t=0, t=1, t=2, etc.
            x_coord = self.current_index
            
            # Y coordinate from UAR or flows depending on current mode
            if self._use_uar_data:
                y_coord = self.data.uar[self.current_index]
            else:
                y_coord = self.data.flows[self.current_index]

            self.current_index += 1
            return (x_coord, y_coord)
        return None
    

    def update_streaming_curve(self) -> None:
        """Update the visualization by adding the next sequential point as a dot."""
        # Get next point if available
        next_point = self.get_next_point()
        
        if next_point is not None:
            # Simply add the new point to the list
            self.visible_points.append(next_point)
            
            # Create a dot for the new point
            x, y = next_point
            point_coord = self.axes.coords_to_point(x, y)
            new_dot = Dot(point_coord, color=COLORS["water"], radius=0.04)
            
            # Add the new dot to the curve (which is now a VGroup of dots)
            if not hasattr(self.curve, 'submobjects') or len(self.curve.submobjects) == 0:
                # First point - initialize curve as VGroup
                self.remove(self.curve)
                self.curve = VGroup(new_dot)
                self.add(self.curve)
            else:
                # More efficient: direct list manipulation
                self.curve.submobjects.append(new_dot)
                # Add to scene immediately (more efficient than curve.add())
                self.add(new_dot)
        elif len(self.visible_points) == 1:
            # Single point - create a VGroup with one dot for consistency
            x, y = self.visible_points[0]
            point_coord = self.axes.coords_to_point(x, y)
            new_dot = Dot(point_coord, color=COLORS["water"], radius=0.04)
            self.remove(self.curve)
            self.curve = VGroup(new_dot)
            self.add(self.curve)
    

    def create_streaming_animation(self, scene, run_time: float = 10) -> None:
        """
        Create a streaming animation that adds points sequentially from t=0 to t+n.
        
        Args:
            scene: The manim scene to add the animation to
            run_time: Total duration of the streaming animation
        """
        total_points = min(len(self.data.flows), self.ws)
        points_per_second = total_points / run_time
        
        def update_func(mob, dt):
            # Add points at steady rate based on elapsed time
            if not hasattr(mob, '_accumulated_time'):
                mob._accumulated_time = 0
            
            mob._accumulated_time += dt
            points_to_add = int(mob._accumulated_time * points_per_second)
            
            # Reset accumulator after adding points
            if points_to_add > 0:
                for _ in range(min(points_to_add, 1)):  # Add max 1 point per frame
                    self.update_streaming_curve()
                mob._accumulated_time = 0
        
        # Create updater animation
        self.add_updater(update_func)
        scene.wait(run_time)
        self.clear_updaters()
    

    def animate_step_by_step(self, scene, num_points: int = None, delay: float = 0.1) -> None:
        """
        Animate adding points one by one with visible steps.
        
        Args:
            scene: The manim scene
            num_points: Number of points to add (default: window_size * 2)
            delay: Time delay between each point addition
        """
        if num_points is None:
            num_points = min(len(self.data.flows), self.ws * 2)
        
        for i in range(num_points):
            self.update_streaming_curve()
            scene.wait(delay)
    
    
    def transform_to_unit_area_and_log_scale(self, scene=None, animate=True) -> None:
        """Transform to UAR log scale following the pattern from create_log_space_transform."""
        
        # Transform UAR data to log space (like lqdf = np.log10(qdf))
        uar = np.clip(self.data.uar, LOG_EPSILON, None)  # Use standard epsilon
        
        # Calculate log range from transformed data
        uar_min, uar_max = np.nanmin(uar[:self.ws]), np.nanmax(uar[:self.ws]) 
        assert uar_min > 0, f"UAR data must be positive for log scale: {uar_min:3f}"
        uar_step = np.round((uar_max - uar_min) / 6, -1)

        # Create UAR axes aligned to current axes intersection
        
        uar_axes = Axes(
            x_range=self.axes.x_range,
            y_range=[0, uar_max*1.1, uar_step],
            x_length=self.axes.x_length,
            y_length=self.axes.y_length,
            axis_config=self.axis_config,
        )
        # Position UAR axes to match original axes position exactly
        uar_axes.move_to(self.axes)
                
        # Create log axes with proper log scaling
        log_y_min = max(LOG_EPSILON, np.min(uar[:self.ws]))  # Avoid log(0) with standard epsilon
        # update log axis number precision display
        log_axis_config = self.axis_config.copy()
        log_axis_config["scaling"] = LogBase(10)
        log_axis_config["decimal_number_config"] = {"num_decimal_places": 1}
        
        log_axes = Axes(
            x_range=self.axes.x_range,
            y_range=[1, 3, 0.25],  # Log range based on actual data
            x_length=self.axes.x_length,
            y_length=self.axes.y_length,
            tips=False,
            axis_config=self.axis_config,
            y_axis_config=log_axis_config,
        )
        # Position log axes to match UAR axes position exactly
        log_axes.move_to(self.axes)
        
        # Create new UAR label using proper axis method
        # Place y-axis label along the y-axis, centered vertically
        uar_y_label = uar_axes.get_y_axis_label(
            Tex("UAR $[L/s/\\text{km}^2]$").scale(0.75).rotate(90 * DEGREES),
            edge=LEFT,
            direction=LEFT,
            buff=0.3,
        )

        # Single set approach: Update existing dots in place
        if not (hasattr(self.curve, 'submobjects') and len(self.curve.submobjects) > 0):
            # If no dots exist, this shouldn't happen, but create empty VGroup as fallback
            self.curve = VGroup()
            self.add(self.curve)

        # Transform text
        log_space_text = Text("Log transform", font_size=28).next_to(log_axes, UP).shift(DOWN * 0.25)
        
        if scene and animate:
            # Phase 1: Transform axes and labels, move dots to UAR coordinates
            uar_animations = []
            for i, dot in enumerate(self.curve.submobjects):
                if i < len(self.visible_points) and i < len(uar):
                    x, _ = self.visible_points[i]
                    uar_y = uar[i]
                    uar_coord = uar_axes.coords_to_point(x, uar_y)
                    uar_animations.append(dot.animate.move_to(uar_coord))
            
            scene.play(
                FadeOut(self.axes), Create(uar_axes),
                ReplacementTransform(self.y_label, uar_y_label),
                *uar_animations  # Move existing dots to UAR positions
            )
            
            # Update internal structure
            self.remove(self.axes, self.y_label)
            self.add(uar_axes, uar_y_label)
            self._use_uar_data = True  # Switch to UAR data
            
            scene.wait(1)
            
            # Phase 2: Transform to log scale, move dots to log coordinates
            log_animations = []
            for i, dot in enumerate(self.curve.submobjects):
                if i < len(self.visible_points) and i < len(uar):
                    x, _ = self.visible_points[i]
                    log_y = max(log_y_min, uar[i])
                    log_coord = log_axes.coords_to_point(x, log_y)
                    log_animations.append(dot.animate.move_to(log_coord))
            
            scene.play(
                Write(log_space_text),
                ReplacementTransform(uar_axes, log_axes),
                *log_animations  # Move existing dots to log positions
            )
            
            # Update internal structure
            self.remove(uar_axes)
            self.add(log_axes)
            
            scene.wait(1)
            scene.play(FadeOut(log_space_text))
            
        else:
            # Non-animated: Update dots directly to final log positions
            for i, dot in enumerate(self.curve.submobjects):
                if i < len(self.visible_points) and i < len(uar):
                    x, _ = self.visible_points[i]
                    log_y = max(log_y_min, uar[i])
                    log_coord = log_axes.coords_to_point(x, log_y)
                    dot.move_to(log_coord)
            
            # Update structure directly
            self.remove(self.axes, self.y_label)
            self.add(log_axes, uar_y_label)
        
        # Update state - keep the same curve object but update axes references
        self.axes, self.y_label = log_axes, uar_y_label
        self.y_range = log_axes.y_range
        self.visible_points.clear()
        self.current_index = 0

    
    def animate_concurrent_observations(self, fdc_plot: 'FDCPlot', scene, 
                                       num_observations: int = 10, 
                                       delay: float = 0.4) -> None:
        """Animate adding observations to both TimeSeries and FDC concurrently.
        
        Args:
            fdc_plot: FDC plot with PMF functionality to update concurrently
            scene: Manim scene for animations
            num_observations: Number of observations to add
            delay: Time between observations
        """
        # Get bin boundaries from the FDC plot for consistent bin assignment

        for _ in range(num_observations):
            # Get the next point manually to determine bin assignment
            next_point = self.get_next_point()
            if next_point is None:
                break
                
            # Update the curve
            self.update_streaming_curve()
            
            # Determine bin using FDC plot's exact bin boundaries
            x, y = next_point
            
            # Debug: print the values to understand what's happening
            bin_index = np.digitize(y, fdc_plot.bin_y_edges) - 1
            bin_index = max(0, min(len(fdc_plot.bin_y_edges)-2, bin_index))  # Clamp to valid range
            
            # Update FDC with the correctly assigned bin
            fdc_plot.add_observation(bin_index, scene=scene, run_time=0.5)
            
            # Brief pause between observations
            scene.wait(delay/2)
    
    
    def reset_stream(self, scene=None, animate=True) -> None:
        """Reset the streaming animation to start from the beginning."""
        if animate and scene and hasattr(self, 'curve'):
            scene.play(FadeOut(self.curve), run_time=0.6)
        
        # Simple reset
        self.current_index = 0
        self.visible_points.clear()
        
        if hasattr(self, 'curve'):
            self.remove(self.curve)
        
        self.curve = VGroup()
        self.add(self.curve)
    
    
    def get_streaming_info(self) -> Dict[str, Union[int, float]]:
        """Get information about the current streaming state."""
        return {
            "current_index": self.current_index,
            "visible_points": len(self.visible_points),
            "window_size": self.ws,
            "total_data_points": len(self.data.flows),
            "progress_percent": (self.current_index / len(self.data.flows)) * 100
        }


class FDCPlot(VGroup):
    """Reusable Flow Duration Curve plot component."""
    
    def __init__(
        self,
        data_source: Union[StreamflowData, MonitoringStation],
        timeseries: Optional['TimeSeries'] = None,
        width: float = 6,
        height: float = 4,
        x_range: Tuple[float, float] = (0, 100),
        y_range: Optional[Tuple[float, float]] = None,
        set_y_label: bool = True,
        residual_epsilon: float = 1e-3,  # Edge trimming factor for residual-based metrics
        **kwargs
    ):
        super().__init__(**kwargs)
        
        # Extract StreamflowData from MonitoringStation if needed
        if isinstance(data_source, MonitoringStation):
            self.station = data_source
            self.data = data_source.streamflow_data
        else:
            self.station = None
            self.data = data_source
        
        if self.data is None:
            raise ValueError("No streamflow data available")
        
        self.width = width
        self.height = height
        self.residual_epsilon = residual_epsilon  # Edge trimming for residual-based metrics (NAE, RMSE, NSE)
        
        # Use y_range from timeseries if provided
        if timeseries and hasattr(timeseries, 'y_range'):
            y_range = timeseries.y_range
        elif y_range is None:
            y_range = [1, 3, 0.25]  # Default log range
        
        # Create FDC axes
        self.axes = Axes(
            x_range=[0, 100, 20],
            y_range=y_range,
            x_length=timeseries.axes.x_length if timeseries else width,
            y_length=timeseries.axes.y_length if timeseries else height,
            tips=False,
            y_axis_config={
                "scaling": LogBase(10),
                "include_numbers": False,
            },
            x_axis_config={
                "include_numbers": True,
            },
            axis_config={"color": COLORS["neutral"], "font_size": 24},
        )
        
        # Position plot to the right of the timeseries plot if provided
        if timeseries:
            self.axes.next_to(timeseries, RIGHT).shift(RIGHT * 0.2, UP * 0.22)
            
        # Add labels using Text instead of Tex to avoid potential issues
        self.x_label = self.axes.get_x_axis_label(
            Text("Exceedance Probability [%]", font_size=24),
            edge=DOWN,
            direction=DOWN,
            buff=0.2,
        )
        self.y_label = VGroup()
        if set_y_label:
            self.y_label = self.axes.get_y_axis_label(
                Text("UAR [L/s/km²]", font_size=24).rotate(90 * DEGREES),
                edge=LEFT,
                direction=LEFT,
                buff=0.2,
            )
        
        # Initialize containers for series (keep as instance attributes, not in VGroup)
        self._series_registry = {}  # Dictionary to store different series by name
        self._points_registry = {}  # Dictionary to store points for each series
        
        # Add everything to the group
        self.add(self.axes, self.x_label, self.y_label)

    
    def update_series(self, name: str, x_data: np.ndarray, y_data: np.ndarray) -> None:
        """Update an existing series with new data."""
        if name not in self._series_registry:
            raise ValueError(f"Series '{name}' not found. Add it first with add_series().")
            
        # Store new data
        self._points_registry[name] = (x_data, y_data)
        
        # Update the visual curve
        old_curve = self._series_registry[name]
        
        # Create new curve with updated data
        def curve_func(x):
            return np.interp(x, x_data, y_data)
            
        new_curve = self.axes.plot(
            curve_func,
            x_range=[np.min(x_data), np.max(x_data)],
            color=old_curve.color
        )
        
        # Replace the old curve
        self.remove(old_curve)
        self.add(new_curve)
        self._series_registry[name] = new_curve
        

    def add_series(self, name: str, x_data: np.ndarray, y_data: np.ndarray, 
                   color: str = None, style: str = "line", animate: bool = True, scene=None) -> None:
        """
        Add a new data series to the FDC plot.
        
        Args:
            name: Unique identifier for the series
            x_data: Exceedance probabilities (0-100%)
            y_data: Flow values
            color: Color for the series (default: uses COLORS palette)
            style: "line", "dots", or "both"
            animate: Whether to animate the series creation
            scene: Manim scene for animations
        """
        if color is None:
            color = COLORS["water"]
        
        # Convert data to screen coordinates
        screen_points = []
        for x, y in zip(x_data, y_data):
            point = self.axes.coords_to_point(x, y)
            screen_points.append(point)
        
        # Create series objects based on style
        series_objects = VGroup()
        
        if style in ["dots", "both"]:
            dots = VGroup()
            for point in screen_points:
                dot = Dot(point, color=color, radius=0.05)
                dots.add(dot)
            series_objects.add(dots)
            self._points_registry[name] = dots
        
        if style in ["line", "both"]:
            if len(screen_points) > 1:
                line = VMobject(color=color, stroke_width=3)
                line.set_points_smoothly(screen_points)
                series_objects.add(line)
            
        # Store series
        self._series_registry[name] = {
            "objects": series_objects,
            "x_data": x_data.copy(),
            "y_data": y_data.copy(),
            "color": color,
            "style": style
        }
        
        # Add to plot and animate if requested
        self.add(series_objects)
        if animate and scene:
            scene.play(Create(series_objects))
    
    def update_series(self, name: str, x_data: np.ndarray, y_data: np.ndarray, 
                      animate: bool = True, scene=None) -> None:
        """
        Update an existing series with new data.
        
        Args:
            name: Series identifier
            x_data: New exceedance probabilities
            y_data: New flow values
            animate: Whether to animate the update
            scene: Manim scene for animations
        """
        if name not in self._series_registry:
            raise ValueError(f"Series '{name}' not found")
        
        series_info = self._series_registry[name]
        old_objects = series_info["objects"]
        
        # Create new objects with updated data
        screen_points = []
        for x, y in zip(x_data, y_data):
            point = self.axes.coords_to_point(x, y)
            screen_points.append(point)
        
        new_objects = VGroup()
        
        if series_info["style"] in ["dots", "both"]:
            new_dots = VGroup()
            for point in screen_points:
                dot = Dot(point, color=series_info["color"], radius=0.05)
                new_dots.add(dot)
            new_objects.add(new_dots)
            self._points_registry[name] = new_dots
        
        if series_info["style"] in ["line", "both"]:
            if len(screen_points) > 1:
                new_line = VMobject(color=series_info["color"], stroke_width=3)
                new_line.set_points_smoothly(screen_points)
                new_objects.add(new_line)
        
        # Update stored data
        series_info["x_data"] = x_data.copy()
        series_info["y_data"] = y_data.copy()
        
        # Animate update
        if animate and scene:
            scene.play(Transform(old_objects, new_objects))
        else:
            self.remove(old_objects)
            self.add(new_objects)
        
        series_info["objects"] = new_objects
    
    def get_series_data(self, name: str) -> Tuple[np.ndarray, np.ndarray]:
        """Get the current data for a series."""
        if name not in self._series_registry:
            raise ValueError(f"Series '{name}' not found")
        
        series_info = self._series_registry[name]
        return series_info["x_data"], series_info["y_data"]
    
    def remove_series(self, name: str, animate: bool = True, scene=None) -> None:
        """Remove a series from the plot."""
        if name not in self._series_registry:
            raise ValueError(f"Series '{name}' not found")
        
        series_objects = self._series_registry[name]["objects"]
        
        if animate and scene:
            scene.play(FadeOut(series_objects))
        else:
            self.remove(series_objects)
        
        del self._series_registry[name]
        if name in self._points_registry:
            del self._points_registry[name]
    
    def add_observed_fdc(self, animate: bool = True, scene=None) -> None:
        """
        Add the observed FDC from the data source.
        
        Args:
            animate: Whether to animate the series creation
            scene: Manim scene for animations
        """
        if self.data is None:
            raise ValueError("No streamflow data available")
        
        # Compute FDC from the streamflow data
        exceedance_probs, flows = self.data.compute_fdc()
        
        # Add as a series
        self.add_series(
            "observed",
            exceedance_probs,
            flows,
            color=COLORS["water"],
            style="both",  # Both dots and line
            animate=animate,
            scene=scene
        )
    
    def add_model_fdc(self, model_flows: np.ndarray, name: str = "model", 
                      color: str = None, animate: bool = True, scene=None) -> None:
        """
        Add a model/approximate FDC from flow data.
        
        Args:
            model_flows: Array of modeled flow values
            name: Name for the model series
            color: Color for the model (default: accent color)
            animate: Whether to animate the series creation
            scene: Manim scene for animations
        """
        if color is None:
            color = COLORS["accent"]
        
        # For consistency with observed data, convert to UAR if observed data uses UAR
        if self.data.uar is not None and hasattr(self, 'station') and self.station is not None:
            # Convert model flows to UAR using same drainage area
            drainage_area = self.station.drainage_area
            if drainage_area is not None and drainage_area > 0:
                model_uar = 1000 * model_flows / drainage_area
                data_to_use = model_uar
            else:
                data_to_use = model_flows
        else:
            data_to_use = model_flows
        
        # Create temporary StreamflowData object 
        dates = pd.date_range(
            start=datetime(2020, 1, 1),
            periods=len(data_to_use),
            freq='D'
        )
        
        temp_df = pd.DataFrame({
            'Date': dates,
            'flow': data_to_use,  # Use UAR if needed for consistency
        })
        
        # Add UAR column if we converted to UAR
        if 'model_uar' in locals():
            temp_df['UAR'] = model_uar
        
        temp_data = StreamflowData(temp_df)
        
        # Use the SAME exceedance probabilities as the observed data for consistency
        exceedance_probs = get_default_exceedance_probabilities()
        exceedance_probs, flows = temp_data.compute_fdc(exceedance_probs)
        
        # Add as a series
        self.add_series(
            name,
            exceedance_probs,
            flows,
            color=color,
            style="line",  # Just line for models
            animate=animate,
            scene=scene
        )
    
    def add_pmf_derived_fdc(self, pmf_plot: 'PMFPlot', name: str = "pmf_derived",
                           color: str = None, animate: bool = True, scene=None) -> None:
        """
        Add FDC derived from PMF bin data.
        
        Args:
            pmf_plot: PMFPlot object containing binned data
            name: Name for the series
            color: Color for the series
            animate: Whether to animate the series creation
            scene: Manim scene for animations
        """
        if color is None:
            color = COLORS["water"]
        
        # Get PMF bin information
        bin_counts = pmf_plot.bin_counts.copy()
        total_obs = pmf_plot.total_observations
        bin_probabilities = [count / total_obs for count in bin_counts]
        
        # Compute cumulative probabilities (from low flow to high flow)
        cumulative_probs = []
        cumsum = 0
        for prob in bin_probabilities:
            cumsum += prob
            cumulative_probs.append(cumsum)
        
        # Compute exceedance probabilities
        exceedance_probs = [1 - cum_prob for cum_prob in cumulative_probs]
        exceedance_pcts = [prob * 100 for prob in exceedance_probs]
        
        # Get bin y-centers for FDC plotting
        bin_y_centers = []
        for i in range(len(pmf_plot.bin_y_edges) - 1):
            y0, y1 = pmf_plot.bin_y_edges[i], pmf_plot.bin_y_edges[i + 1]
            bin_y_centers.append(np.sqrt(y0 * y1))  # Geometric mean for log scale
        
        # Add as series
        self.add_series(
            name,
            np.array(exceedance_pcts),
            np.array(bin_y_centers),
            color=color,
            style="dots",
            animate=animate,
            scene=scene
        )


class PMFPlot(VGroup):
    """Reusable Probability Mass Function plot component."""
    
    def __init__(
        self,
        data_source: Union[StreamflowData, MonitoringStation],
        timeseries: Optional[np.ndarray] = None,
        width: float = 6,
        height: float = 4,
        x_range: Tuple[float, float] = (0, 100),
        y_range: Optional[Tuple[float, float]] = None,
        n_bins: int = None,  # Default: use FDC_CONFIG
        kld_epsilon: float = None,  # Default: use FDC_CONFIG
        **kwargs
    ):
        super().__init__(**kwargs)
        
        # Extract StreamflowData from MonitoringStation if needed
        if isinstance(data_source, MonitoringStation):
            self.station = data_source
            self.data = data_source.streamflow_data
        else:
            self.station = None
            self.data = data_source
        
        if self.data is None:
            raise ValueError("No streamflow data available")
        
        # Use centralized configuration for defaults
        if n_bins is None:
            n_bins = get_default_pmf_bins()
        if kld_epsilon is None:
            kld_epsilon = FDC_CONFIG["log_epsilon"]
        
        # Create axes
        # Access attributes from another TimeSeries instance (passed as 'timeseries')
        # For example, use timeseries.axes.x_length and timeseries.axes.y_length
        # Use y_range from timeseries.axes if provided, else default to log scale
        y_range = timeseries.axes.y_range

        # Create clean FDC axes with log scaling
        self.axes = Axes(
            x_range=[0, 100, 20],
            y_range=y_range,
            x_length=timeseries.axes.x_length if timeseries else width,
            y_length=timeseries.axes.y_length if timeseries else height,
            tips=False,
            y_axis_config={
                "scaling": LogBase(10),
                "include_numbers": False,
            },
            x_axis_config={
                "include_numbers": True,
            },
            axis_config={"color": COLORS["neutral"], "font_size": 24},
        )
        # Position plot to the right of the timeseries plot if provided
        self.axes.next_to(timeseries, RIGHT).shift(RIGHT * 0.2, UP * 0.22)
        
        self.width = width
        self.height = height
        self.kld_epsilon = kld_epsilon  # Prior smoothing for KLD (uniform distribution in denominator)
        self.initialize_pmf_data(n_bins)
        
        # Compute FDC
        self.exceedance_probs, self.fdc_uar = self.data.compute_fdc()
  
        # Add labels
        self.x_label = self.axes.get_x_axis_label(
            Tex("Probability Mass [\\%]").scale(0.75),
            edge=DOWN,
            direction=DOWN,
            buff=0.2,
        )
        
        # Add everything to the group
        self.add(self.axes, self.x_label)#, self.y_label)


    def add_logspace_bin_lines(self, scene=None, animate=True, initial_pct=100) -> VGroup:
        """Add hbars spanning the x-range alternately coloured to act as "bins" in animating 
        the FDC evoluation."""
        bars = VGroup()
        
        # Create bins from consecutive boundaries (bins[i] to bins[i+1])
        for i in range(len(self.bin_y_edges) - 1):
            y0, y1 = self.bin_y_edges[i], self.bin_y_edges[i + 1]
            c = COLORS["accent"] if i % 2 == 0 else COLORS["neutral"]
            # polygons are DL, DR, UR, UL, DL -- counter-clockwise
            poly = VMobject(
                fill_color=c, fill_opacity=0.18, stroke_width=0
            ).set_points_as_corners([
                self.axes.coords_to_point(x, y)
                for x, y in [(0, y0), (initial_pct, y0), (initial_pct, y1), (0, y1), (0, y0)]
            ])
            bars.add(poly)

        if scene and animate:
            scene.play(Create(bars))
        self.bars = bars
        self.add(bars)


    def initialize_pmf_data(self, n_bins) -> None:
        """Set up PMF mode by adding probability tracking to existing bars."""
        
        self.n_bins = n_bins
        self.bin_counts = [1] * self.n_bins  # Start with uniform prior
        y_min = max(LOG_EPSILON, self.axes.y_range[0])  # Avoid log(0) with standard epsilon
        y_max = self.axes.y_range[1]
        self.bin_y_edges = np.power(10, np.linspace(y_min, y_max, 9))  # Base 10 for log10 axes
        # Simple counters
        self.total_observations = np.sum(self.bin_counts)
        
        # ValueTrackers for probability percentages
        self.initial_pct = 100 / self.n_bins
        self.probability_trackers = [ValueTracker(self.initial_pct) for _ in range(self.n_bins)]


    def create_linked_fdc(self, fdc_plot: 'FDCPlot', scene=None, animate=True) -> None:
        """Create an FDC curve that updates dynamically with PMF bar values."""
        self.linked_fdc_plot = fdc_plot
        
        # Calculate initial FDC points from current PMF state
        fdc_x, fdc_y = self._compute_fdc_from_pmf()
        
        # Add the dynamic FDC series
        self.linked_fdc_plot.add_series(
            name="pmf_derived",
            x_data=fdc_x,
            y_data=fdc_y,
            color=COLORS["water"],
            style="line",
            animate=animate,
            scene=scene
        )
        
        # Store reference to the FDC curve for updates
        self._fdc_curve = self.linked_fdc_plot._series_registry["pmf_derived"]
        
    def _compute_fdc_from_pmf(self) -> Tuple[np.ndarray, np.ndarray]:
        """Compute FDC points from current PMF bin probabilities."""
        if not hasattr(self, 'probability_trackers') or not hasattr(self, 'bin_y_edges'):
            # Default uniform distribution if not initialized
            n_bins = len(self.bin_y_edges) - 1 if hasattr(self, 'bin_y_edges') else 8
            probabilities = [100.0 / n_bins] * n_bins
            if not hasattr(self, 'bin_y_edges'):
                y_min = max(0.001, self.axes.y_range[0])
                y_max = self.axes.y_range[1]
                self.bin_y_edges = np.power(10, np.linspace(y_min, y_max, n_bins + 1))
        else:
            # Get current probabilities from trackers
            probabilities = [tracker.get_value() for tracker in self.probability_trackers]
        
        # Convert PMF to CDF (cumulative probabilities)
        cumulative_probs = np.cumsum(probabilities)
        
        # Create FDC points: exceedance probability = 100 - cumulative probability
        fdc_x = 100 - cumulative_probs  # Exceedance probabilities
        
        # Y values are the geometric centers of bins (UAR values)
        fdc_y = []
        for i in range(len(self.bin_y_edges) - 1):
            y0, y1 = self.bin_y_edges[i], self.bin_y_edges[i + 1]
            y_center = np.sqrt(y0 * y1)  # Geometric mean for log scale
            fdc_y.append(y_center)
        
        return np.array(fdc_x), np.array(fdc_y)
    
    def update_linked_fdc(self) -> None:
        """Update the linked FDC curve based on current PMF state."""
        if hasattr(self, 'linked_fdc_plot') and hasattr(self, '_fdc_curve'):
            # Compute new FDC points
            fdc_x, fdc_y = self._compute_fdc_from_pmf()
            
            # Update the series data
            self.linked_fdc_plot.update_series("pmf_derived", fdc_x, fdc_y)

    def setup_pmf_mode(self, scene) -> None:
        if not hasattr(self, 'bars') or len(self.bars) == 0:
            raise ValueError("Bars not initialized. Call add_logspace_bin_lines() first.")
                    
        # Single loop to update bars and add labels
        self.probability_labels = VGroup()
        animations = []
        
        for i, (bar, tracker) in enumerate(zip(self.bars, self.probability_trackers)):
            # Change fill color and opacity
            bar.set_fill(COLORS['neutral'], opacity=0.5)
            
            # Get the bin's y-range from the bin_y_edges (same as original creation)
            y0 = self.bin_y_edges[i]      # bottom y-value of this bin
            y1 = self.bin_y_edges[i + 1]  # top y-value of this bin
            
            # Create new bar shape using the SAME coordinate system as original
            new_corners = [
                self.axes.coords_to_point(0, y0),
                self.axes.coords_to_point(self.initial_pct, y0), 
                self.axes.coords_to_point(self.initial_pct, y1),
                self.axes.coords_to_point(0, y1),
                self.axes.coords_to_point(0, y0)
            ]
            
            # Animate the bar shape change
            animations.append(bar.animate.set_points_as_corners(new_corners))
            
            # Add percentage label that tracks bar right edge
            label = DecimalNumber(
                number=self.initial_pct, num_decimal_places=1, 
                font_size=18, color=COLORS["accent"]
            )
            
            # Position label at bar's vertical center, to the right of initial bar edge
            bin_center_y = bar.get_center()[1]
            initial_right_x = self.axes.coords_to_point(self.initial_pct, 1)[0]
            label.move_to([initial_right_x + 0.2, bin_center_y, 0])

            # Add updater to track both percentage value AND right edge position
            def update_label(lbl, t=tracker, b=bar, bin_idx=i):
                lbl.set_value(round(t.get_value(), 1))
                # Position label at right edge of bar + buffer
                right_edge_x = b.get_right()[0]
                bin_center_y = b.get_center()[1]
                lbl.move_to([right_edge_x + 0.4, bin_center_y, 0])

            label.add_updater(update_label)
            self.probability_labels.add(label)
            animations.append(Create(label))
        
        # Animate all changes together
        scene.play(*animations)
        self.add(self.probability_labels)

    
    def add_observation(self, bin_index: int, scene=None, run_time: float = 0.5) -> None:
        """Add observation to bin and update PMF bars by changing their right edge."""

        #check if bars exist
        if not hasattr(self, 'bars') or len(self.bars) == 0:
            raise ValueError("Bars not initialized. Call add_logspace_bin_lines() first.")            
        
        # Update counts
        self.bin_counts[bin_index] += 1  
        self.total_observations = sum(self.bin_counts)  # Recalculate total from actual counts
        
        # Calculate new percentages
        new_percentages = [(count / self.total_observations) * 100 for count in self.bin_counts]
                
        # Animate the probability trackers AND modify bar shapes
        animations = []
        for i, (tracker, new_pct, bar) in enumerate(zip(self.probability_trackers, new_percentages, self.bars)):
            animations.append(tracker.animate.set_value(new_pct))
            
            # Get the bin's y-coordinates to ensure consistency with setup_pmf_mode
            y0 = self.bin_y_edges[i]      # bottom y-value of this bin
            y1 = self.bin_y_edges[i + 1]  # top y-value of this bin
            
            # Use EXACTLY the same coordinate generation as add_logspace_bin_lines
            new_corners = [
                self.axes.coords_to_point(x, y)
                for x, y in [(0, y0), (new_pct, y0), (new_pct, y1), (0, y1), (0, y0)]
            ]
            
            # Update bar shape immediately (no animation to avoid conflicts)
            animations.append(bar.animate.set_points_as_corners(new_corners))
                                
        if scene:
            # Only animate the trackers, update bars immediately
            scene.play(*animations, run_time=run_time)
        else:
            # Non-animated update
            for tracker, new_pct in zip(self.probability_trackers, new_percentages):
                tracker.set_value(new_pct)
        
        # Update linked FDC curve if it exists
        self.update_linked_fdc()

    
    def animate_pmf_updating(self, timeseries: 'TimeSeries', scene, num_observations: int = 20) -> None:
        """Animate PMF updating with concurrent observations from timeseries."""
        # clear the observations first
        timeseries.reset_stream(scene=scene, animate=False)  # No animation needed since it should be empty
        # Set up PMF mode on existing FDC bars
        self.setup_pmf_mode(scene)
        # Reset timeseries to start fresh
        scene.wait(1)        
        # Animate concurrent observations
        timeseries.animate_concurrent_observations(self, scene, num_observations)



def load_monitoring_station(station_id: str) -> MonitoringStation:
    """
    Load a monitoring station with cached data and attributes.
    
    Args:
        station_id: Station identifier (e.g., "05BB001")
    
    Returns:
        MonitoringStation instance
    """
    return MonitoringStation(station_id)

def load_sample_streamflow(station_id: str = "05BB001") -> StreamflowData:
    """
    Load sample streamflow data for demonstration (backward compatibility).
    
    Args:
        station_id: Station identifier
    
    Returns:
        StreamflowData instance
    """
    station = load_monitoring_station(station_id)
    return station.streamflow_data

def clear_station_cache() -> None:
    """Clear the global station data cache."""
    global _STATION_CACHE
    _STATION_CACHE.clear()

def load_wsc_data(station_id: str, start_date: str = None, end_date: str = None) -> Optional[MonitoringStation]:
    """
    Load real WSC streamflow data (placeholder for future implementation).
    
    Args:
        station_id: WSC station identifier (e.g., "05BB001")
        start_date: Start date in YYYY-MM-DD format (optional)
        end_date: End date in YYYY-MM-DD format (optional)
    
    Returns:
        MonitoringStation instance or None if data unavailable
    """
    # TODO: Implement WSC API integration with date filtering
    # For now, return monitoring station with available data
    print(f"Loading WSC data for station {station_id} (using available data)")
    return load_monitoring_station(station_id)

# ============================================================================
# VISUALIZATION COMPONENTS
# ============================================================================


def align_axes_intersections(source_axes: Axes, target_axes: Axes) -> None:
    """Align target axes so its intersection matches source axes intersection.
    
    This ensures perfect visual alignment of axis intersection points,
    which is crucial for smooth transformations.
    
    Args:
        source_axes: Reference axes (stay in place)
        target_axes: Axes to move (will be repositioned)
    """
    source_intersection = source_axes.coords_to_point(source_axes.x_range[0], source_axes.y_range[0])
    target_intersection = target_axes.coords_to_point(target_axes.x_range[0], target_axes.y_range[0])
    
    # Shift target axes so intersections align perfectly
    shift_vector = source_intersection - target_intersection
    target_axes.shift(shift_vector)



# ============================================================================
# PERFORMANCE METRICS
# ============================================================================

class PerformanceMetrics:
    """Compute performance metrics for FDC estimation."""
    
    @staticmethod
    def nash_sutcliffe(observed: np.ndarray, predicted: np.ndarray) -> float:
        """Compute Nash-Sutcliffe Efficiency."""
        return 1 - np.sum((observed - predicted)**2) / np.sum((observed - np.mean(observed))**2)
    
    @staticmethod
    def rmse(observed: np.ndarray, predicted: np.ndarray) -> float:
        """Compute Root Mean Square Error."""
        return np.sqrt(np.mean((observed - predicted)**2))
    
    @staticmethod
    def percent_bias(observed: np.ndarray, predicted: np.ndarray) -> float:
        """Compute Percent Bias."""
        return 100 * np.sum(predicted - observed) / np.sum(observed)
    
    @staticmethod
    def log_nse(observed: np.ndarray, predicted: np.ndarray) -> float:
        """Compute Nash-Sutcliffe Efficiency on log10-transformed flows."""
        log_obs = np.log10(observed + LOG_EPSILON)  # Avoid log(0), use log10 for consistency
        log_pred = np.log10(predicted + LOG_EPSILON)
        return PerformanceMetrics.nash_sutcliffe(log_obs, log_pred)

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_axis_label(text: str, font_size: int = 20, color: str = None) -> Text:
    """Create axis label using Text instead of LaTeX to avoid dependencies."""
    if color is None:
        color = COLORS["neutral"]
    return Text(text, font_size=font_size, color=color)

def create_title_slide(title: str, subtitle: str = "") -> VGroup:
    """Create a standardized title slide."""
    title_text = Text(title, font_size=62, color=COLORS["primary"])
    
    elements = [title_text]
    
    if subtitle:
        subtitle_text = Text(subtitle, font_size=36, color=COLORS["neutral"], line_spacing=1.2)
        subtitle_text.next_to(title_text, DOWN, buff=0.5, aligned_edge=LEFT)
        elements.append(subtitle_text)
    
    title_group = VGroup(*elements)
    return title_group

def create_equation_box(equation: str, title: str = "", font_size=36) -> VGroup:
    """Create a boxed equation with optional title."""
    eq = MathTex(equation, font_size=font_size)
    box = SurroundingRectangle(eq, color=COLORS["neutral"], buff=0.3)
    
    elements = [box, eq]
    
    if title:
        title_text = Text(title, font_size=28, color=COLORS["neutral"])
        title_text.next_to(box, UP, buff=0.2)
        elements.append(title_text)
    
    return VGroup(*elements)

def animate_data_points_to_histogram(scene, points: List[Dot], histogram_bars: VGroup) -> None:
    """Animate transformation of scatter points to histogram bars."""
    # This would be implemented in specific scenes
    pass