"""
Scene 2: Model Evaluation and Performance Metrics

This scene demonstrates model evaluation concepts: 
    a. residuals between observed and modeled FDCs
    b. likelihood-based performance metrics for distribution comparison

1. Approximate distribution modeling for ungauged basins
2. Four performance metrics for comparing observed vs modeled distributions:
   - Normalized Absolute Error (NAE)
   - Root Mean Square Error (RMSE)  
   - Nash-Sutcliffe Efficiency (NSE)
   - Kullback-Leibler Divergence (KLD)
"""
import sys
import numpy as np
from pathlib import Path
from scipy.stats import norm
from manim import (UP, DOWN, LEFT, RIGHT, UR, VGroup, Text, MathTex, Create, Write, ORIGIN, 
FadeOut, DashedLine, Arrow, Scene, Transform, ReplacementTransform, DecimalNumber,
Tex, Axes, LogBase, VMobject, Dot, SurroundingRectangle, ValueTracker, Line)

sys.path.append(str(Path(__file__).parent.parent))
from assets import (
    FDCPlot, TimeSeries, PMFPlot, load_monitoring_station, COLORS, 
    create_title_slide, create_equation_box, LOG_EPSILON, PerformanceMetrics
)

class ModelEvaluationScene(Scene):
    """Scene demonstrating model evaluation metrics for FDC estimation."""
    
    def _get_metric_threshold(self, metric_name):
        """Get performance threshold for a given metric."""
        thresholds = {
            "NAE": lambda val: val < 20,   # NAE: < 20% is good
            "RMSE": lambda val: val < 30,   # RMSE: < 20% is good  
            "NSE": lambda val: val > 0.5,   # NSE: > 0.5 is acceptable
            "KLD": lambda val: val < 0.2    # KLD: < 0.2 nats is good
        }
        return thresholds.get(metric_name, lambda val: True)
    
    def construct(self):
        """Main scene construction with model introduction and performance metrics."""
        
        # Initialize the three plots (axes and structure only)
        self.n_steps = 30
        self.setup_plots(n_steps=self.n_steps)

        self.wait(1)
        
        # Add initial data to establish baseline
        self.add_initial_data()
        self.wait(2)
        
        # # Introduce approximate distribution model
        self.introduce_model()
                
        # Create model lines for PMF and FDC
        self.model_probabilities = self.compute_lognormal_model_probabilities()
        self.create_model_lines_for_plotting()
        
        # Show initial model (simple uniform distribution as starting point)
        self.show_initial_model()

        self.wait(2)

        self.play(FadeOut(self.model_heading), FadeOut(self.model_definition))
                
        # # Demonstrate performance metrics
        self.demonstrate_metrics()
        

    def setup_plots(self, n_steps=30):
        """Set up TimeSeries, PMF, and FDC plots - axes, labels, and empty plots only."""
        
        # Load data
        self.station = load_monitoring_station('08MH147')
        
        # Create TimeSeries plot (just the axes and structure)
        self.n_steps = n_steps
        plot_width = 14 / 4
        self.timeseries = TimeSeries(self.station, ws=self.n_steps, width=plot_width, mode="uar_log")
        self.timeseries.to_edge(LEFT, buff=0.25).shift(UP * 1.5)
        self.play(Create(self.timeseries))
        
        # Create PMF plot with KLD epsilon for prior smoothing
        self.pmf_plot = PMFPlot(self.station, timeseries=self.timeseries, width=plot_width, kld_epsilon=1e-6)
        self.pmf_plot.next_to(self.timeseries, RIGHT, buff=0.2)
        self.play(Create(self.pmf_plot))
        self.pmf_plot.add_logspace_bin_lines(scene=self, animate=True, initial_pct=self.pmf_plot.initial_pct)

        # Create FDC plot with residual epsilon for edge trimming
        self.fdc_plot = FDCPlot(self.station, timeseries=self.timeseries, width=plot_width, set_y_label=False, residual_epsilon=1e-3)
        self.fdc_plot.next_to(self.pmf_plot, buff=0.1)
        self.play(Create(self.fdc_plot))
        self.play(self.pmf_plot.bars.animate.set_fill(color=COLORS["water"], opacity=0.5).set_stroke(width=1, opacity=0.3))
        
        # Create linked FDC curve that updates with PMF bars
        self.pmf_plot.create_linked_fdc(self.fdc_plot, scene=self, animate=True)

        self.wait(1)
    

    def add_initial_data(self):
        """Add initial observations to establish baseline PMF and FDC."""
        # reset the current index to the beginning
        self.timeseries.reset_stream()
        
        # Add several observations to get a reasonable PMF
        for i in range(self.n_steps):
            print("Adding point", i)
            # Check if we have more points available
            if self.timeseries.current_index >= len(self.timeseries.data.uar):
                break
            
            # Update the visualization (this calls get_next_point internally)
            self.timeseries.update_streaming_curve()
            
            # Check if a point was actually added
            if len(self.timeseries.visible_points) == 0:
                break
                
            # Get the point that was just added
            x, y = self.timeseries.visible_points[-1]
            bin_index = np.digitize(y, self.pmf_plot.bin_y_edges) - 1
            bin_index = max(0, min(len(self.pmf_plot.bin_y_edges)-2, bin_index))
            
            self.pmf_plot.add_observation(bin_index, scene=self, run_time=0.2)
            self.wait(0.1)
        
        self.wait(1)
        
        # Store current PMF state as "observed"
        self.observed_pmf = np.array([count / self.pmf_plot.total_observations 
                            for count in self.pmf_plot.bin_counts])

        # Compute observed FDC for comparison
        self.compute_observed_fdc()
        

    def compute_observed_fdc(self):
        """Compute observed FDC using same basis as PMF->FDC conversion (bin END points)."""
        
        # Get observed PMF probabilities (same as used in display)
        observed_probs = np.array(self.observed_pmf) * 100  # Convert to percentages
        
        # Build CDF at bin END points (same as _compute_fdc_from_pmf)
        cumulative_probs = np.cumsum(observed_probs)
        
        # FDC exceedance probabilities at bin END points
        self.fdc_exceedance_points = 100 - cumulative_probs
        
        # Flow values at bin centers (same as _compute_fdc_from_pmf)  
        self.fdc_flow_values = []
        for i in range(len(self.pmf_plot.bin_y_edges) - 1):
            y0, y1 = self.pmf_plot.bin_y_edges[i], self.pmf_plot.bin_y_edges[i + 1]
            y_center = np.sqrt(y0 * y1)  # Geometric mean for log scale
            self.fdc_flow_values.append(y_center)
        self.fdc_flow_values = np.array(self.fdc_flow_values)
        
        # For arrows, use 8 evenly spaced quantile points for evaluation
        quantile_edges = np.linspace(0, 100, 9)
        self.quantile_points = (quantile_edges[:-1] + quantile_edges[1:]) / 2
        
        # Interpolate observed FDC flows at quantile evaluation points
        self.observed_fdc = np.interp(
            self.quantile_points,
            self.fdc_exceedance_points[::-1],  # Reverse: high to low exceedance
            self.fdc_flow_values[::-1]         # Reverse: high to low flows  
        )
        

    def introduce_model(self):
        """Introduce the approximate distribution model."""
        
        # Add heading
        model_heading = Text(
            "Estimated Distribution Model", 
            font_size=32, 
            color=COLORS["accent"]
        ).next_to(self.pmf_plot.axes, DOWN, buff=1.0)

        # create a multiline equation box below the heading
        # defining the model as a normal distribution in log space
        # and mean and standard deviation parameters
        model_equations = VGroup(
            MathTex(r"\log X \sim \mathcal{N}(\hat{\mu}, \hat{\sigma}^2)", font_size=28),
            MathTex(r"\hat{\mu} = \frac{1}{N}\sum_{i=1}^{N} \log x_i, \quad \hat{\sigma}^2 = \frac{1}{N}\sum_{i=1}^{N} (\log x_i - \hat{\mu})^2", font_size=24),
        ).arrange(DOWN, buff=0.3, aligned_edge=LEFT)
        
        # Create a surrounding box
        model_box = SurroundingRectangle(model_equations, color=COLORS["neutral"], buff=0.3)
        model_definition = VGroup(model_box, model_equations).next_to(model_heading, DOWN, buff=0.5)

        self.play(Write(model_heading))
        self.play(Write(model_definition))
        self.model_heading = model_heading
        self.model_definition = model_definition

 
    def compute_lognormal_model_probabilities(self):
        """Create model lines representing a normal distribution about the mean of observed data."""
        
        # Get the observed UAR data from the first n_steps points
        observed_uar = self.station.streamflow_data.uar[:self.n_steps]
        
        # Compute statistics for normal distribution model
        # Work in log space since we're using log-scale axes
        log_uar = np.log10(observed_uar)
        mean_log_uar = np.mean(log_uar)
        std_log_uar = np.std(log_uar)
        
        # Create normal distribution probabilities for each PMF bin
        model_probs = []
        for i in range(len(self.pmf_plot.bin_y_edges) - 1):
            y0 = self.pmf_plot.bin_y_edges[i]
            y1 = self.pmf_plot.bin_y_edges[i + 1]
            
            # Convert bin edges to log space
            log_y0 = np.log10(y0)
            log_y1 = np.log10(y1)
            
            # Integrate normal PDF over the bin range
            prob = norm.cdf(log_y1, mean_log_uar, std_log_uar) - norm.cdf(log_y0, mean_log_uar, std_log_uar)
            model_probs.append(prob)  # Keep as fraction (0-1)
        
        # Normalize to ensure they sum to 1.0, then convert to percentages for display
        total_prob = sum(model_probs)
        if total_prob > 0:
            model_probs = [p / total_prob for p in model_probs]  # Keep as fractions (0-1)
        else:
            # Fallback to uniform if calculation fails
            n_bins = len(self.pmf_plot.bin_y_edges) - 1
            model_probs = [1.0 / n_bins] * n_bins

        return np.array(model_probs)
        

        
    def create_model_lines_for_plotting(self):
        """Create VMobject lines for model PMF and FDC for plotting."""
        
        # Create PMF model line (normal distribution curve)
        pmf_model_points = []
        for i, prob in enumerate(self.model_probabilities):
            y0 = self.pmf_plot.bin_y_edges[i]
            y1 = self.pmf_plot.bin_y_edges[i + 1]
            y_center = np.sqrt(y0 * y1)  # Geometric mean for log scale
            
            right_point = self.pmf_plot.axes.coords_to_point(prob * 100, y_center)
            pmf_model_points.append(right_point)
        
        self.pmf_model_line = VMobject(color=COLORS["accent"], stroke_width=3)
        self.pmf_model_line.set_points_smoothly(pmf_model_points)
        
        # Create corresponding FDC model line using the same method as animation
        exceedance_probs, fdc_flows = self._compute_model_fdc_base()
        
        fdc_model_points = []
        for x, y in zip(exceedance_probs, fdc_flows):
            point = self.fdc_plot.axes.coords_to_point(x, y)
            fdc_model_points.append(point)
        
        self.fdc_model_line = VMobject(color=COLORS["accent"], stroke_width=3)
        self.fdc_model_line.set_points_smoothly(fdc_model_points)

        
    def show_initial_model(self):
        """Show the initial normal distribution model."""
        
        # Add model lines to plots
        self.pmf_plot.add(self.pmf_model_line)
        self.fdc_plot.add(self.fdc_model_line)
        
        # Animate appearance
        self.play(Create(self.pmf_model_line), Create(self.fdc_model_line))
        
        # Add legend
        legend_text = VGroup(
            Text("— Observed", font_size=20, color=COLORS["water"]),
            Text("— Model", font_size=20, color=COLORS["accent"])
        ).arrange(DOWN, aligned_edge=LEFT).to_edge(UR, buff=1.0)
        
        self.play(Write(legend_text))
        self.legend = legend_text
        
        
    def demonstrate_metrics(self):
        """Demonstrate the four performance metrics."""
        
        # Create metrics display area
        metrics_title = Text(
            "Performance Metrics", 
            font_size=34, 
            color=COLORS["primary"]
        ).next_to(self.pmf_plot.axes, DOWN, buff=1.0)
        
        
        self.play(Write(metrics_title))
        
        # Create metric equations and values
        self.create_metric_displays()

        self.wait(2)

        self.play(FadeOut(metrics_title))
        
        # Calculate and show initial metric values
        self.update_all_metrics()

        self.wait(2)

        self.animate_metric_update()
        
        # Demonstrate how metrics change with different models
        self.demonstrate_model_updates()
        

    def create_metric_displays(self):
        """Create display elements for all four metrics in column layout."""
        
        # Create individual columns: each column has value (top), label (middle), equation (bottom)
        metric_columns = VGroup()
        
        # Define metric data with correct formulations and units
        metric_data = [
            {
                "label": "Normalized\nAbsolute Error [%]",
                "equation": r"\text{NAE} = \frac{\sum |X_i - \hat X_i|}{\sum X_i}",
                "abbrev": "NAE",
                "precision": 0,
                "unit": '[-]'
            },
            {
                "label": "Root Mean Square\nError [%] 100(exp(RMSE)-1)", 
                "equation": r"\text{RMSE} = \sqrt{\frac{1}{n}\sum (\log X_i - \log \hat X_i)^2}",
                "abbrev": "RMSE",
                "precision": 0,
                "unit": '[%]'
            },
            {
                "label": "Nash-Sutcliffe\nEfficiency [-]",
                "equation": r"\text{NSE} = 1 - \frac{\sum (\log X_i - \log \hat X_i)^2}{\sum (\log X_i - \overline{\log X})^2}",
                "abbrev": "NSE",
                "precision": 2,
                "unit": '[-]'
            },
            {
                "label": "Kullback-Leibler\nDivergence [bits/sample]",
                "equation": r"D_\text{KL}} = \sum p_i \ln\left(\frac{p_i}{q_i}\right)",
                "abbrev": "KLD",
                "precision": 2,
                "unit": '[nats]'
            }
        ]
        
        # Create trackers for named access (DecimalNumbers will be created but not stored separately)
        self.metrics = {}
        metric_columns = VGroup()
        
        # Create each column with tracker-linked values
        for i, data in enumerate(metric_data):
            metric_name = data["abbrev"]  # Use abbreviation as key (NAE, RMSE, NSE, KLD)
            
            # Create tracker for this metric
            tracker = ValueTracker(0.0)
            self.metrics[metric_name] = {
                "tracker": tracker,
                "threshold": self._get_metric_threshold(metric_name),
                "precision": data.get("precision", 3)
            }
            
            # Value (top of column) - linked to tracker
            value = DecimalNumber(
                0.0, 
                num_decimal_places=data.get("precision", 3), 
                font_size=48, 
                color=COLORS["primary"]
            )
            # Use closure to capture the tracker correctly
            value.add_updater(
                lambda d, t=tracker: d.set_value(t.get_value())
            )
            
            # Store value reference in the metrics dict for color updates
            self.metrics[metric_name]["display"] = value
            
            # Label (middle of column) - compact multiline
            label = Text(data["label"], font_size=16, color=COLORS["neutral"])
            
            # Equation (bottom of column) - smaller
            equation = MathTex(data["equation"], font_size=20)
            
            # Arrange vertically within column
            column = VGroup(value, label, equation).arrange(DOWN, buff=0.2)
            metric_columns.add(column)
        
        # Arrange columns horizontally across bottom half of screen
        metric_columns.arrange(RIGHT, buff=0.5).to_edge(DOWN, buff=0.5)
        
        # Animate creation
        self.play(Write(metric_columns))
        
        # Store references for updating
        self.metric_columns = metric_columns
        self.metric_labels = VGroup(*[col[1] for col in metric_columns])  # Labels (middle elements)
        self.metric_equations = VGroup(*[col[2] for col in metric_columns])  # Equations (bottom elements)


    def compute_performance_metrics(self):
        """Compute all four performance metrics with correct scales and units."""

        if self.model_probabilities is None:
            model_probs = [1.0/len(self.pmf_plot.bars)] * len(self.pmf_plot.bars)
            self.model_probabilities = np.array(model_probs)

        assert np.isclose(np.sum(self.model_probabilities), 1.0), f"Model probabilities do not sum to 1: {np.sum(self.model_probabilities)}"
        # Use shared method for model FDC at quantile points
        model_fdc_uar = self.compute_model_fdc_at_quantiles()

        model_fdc_uar = np.array(model_fdc_uar)

        # 1. NAE - Linear scale
        nae = 100 * np.sum(np.abs(self.observed_fdc - model_fdc_uar)) / np.sum(self.observed_fdc)

        # 2. RMSE - Log10 scale to match axes scaling and model computation
        log10_rmse = PerformanceMetrics.rmse(
            np.log10(self.observed_fdc + LOG_EPSILON), 
            np.log10(model_fdc_uar + LOG_EPSILON)
        )
        # Convert log10 RMSE to percentage: 10^(log10_rmse) - 1
        rmse_percent = 100 * (10**(log10_rmse) - 1)
        
        # 3. NSE - Log scale using log10 to match axes scaling
        nse = PerformanceMetrics.nash_sutcliffe(
            np.log10(self.observed_fdc + LOG_EPSILON), 
            np.log10(model_fdc_uar + LOG_EPSILON)
        )
        
        # 4. Kullback-Leibler Divergence - on proper PMF probabilities (must sum to 1)       
        p_safe = self.observed_pmf / np.sum(self.observed_pmf)
        q_safe = self.model_probabilities

        print('p safe:', p_safe)
        print('q safe:', q_safe)
        
        # Verify proper probability masses
        assert np.abs(np.sum(p_safe) - 1.0) < 1e-10, f"P does not sum to 1: {np.sum(p_safe)}"
        assert np.abs(np.sum(q_safe) - 1.0) < 1e-10, f"Q does not sum to 1: {np.sum(q_safe)}"
        
        # Compute KLD with proper probability masses
        p_mask = p_safe > 0
        kld = np.sum(p_safe[p_mask] * np.log2(p_safe[p_mask] / q_safe[p_mask]))  # log2 for KLD in bits
        
        return nae, rmse_percent, nse, kld
        
    
    def update_all_metrics(self):
        """Update all metric displays with current values."""
        
        nae, rmse, nse, kld = self.compute_performance_metrics()
        
        # Prepare all animations - tracker changes will automatically update display values
        tracker_animations = []
        color_animations = []
        
        metric_values = {"NAE": nae, "RMSE": rmse, "NSE": nse, "KLD": kld}
        
        for metric_name, new_val in metric_values.items():
            metric_info = self.metrics[metric_name]
            
            # Animate tracker value (DecimalNumber updates automatically via updater)
            tracker_animations.append(metric_info["tracker"].animate.set_value(new_val))
            
            # Set color based on performance threshold
            is_good = metric_info["threshold"](new_val)
            color = COLORS["success"] if is_good else COLORS["warning"]
            color_animations.append(metric_info["display"].animate.set_color(color))

        # Initialize residual lines for the first time
        if hasattr(self, 'model_probabilities'):
            line_animations = self.create_residual_lines()
    
        # Play animations: values and colors change together
        self.play(*tracker_animations, *color_animations, *line_animations)   
    
    def _compute_model_fdc_base(self):
        """Core FDC computation method - used by all other FDC methods for consistency."""

        model_probs = self.model_probabilities
        
        # Create CDF from PMF
        model_cdf = np.cumsum(model_probs)
        
        # Convert to exceedance probabilities
        model_exceedance = 100.0 * (1.0 - model_cdf)
        
        # Flow values at bin centers (geometric mean for log scale)
        model_flows = []
        for i in range(len(self.pmf_plot.bin_y_edges) - 1):
            y0, y1 = self.pmf_plot.bin_y_edges[i], self.pmf_plot.bin_y_edges[i + 1]
            y_center = np.sqrt(y0 * y1)
            model_flows.append(y_center)
        model_flows = np.array(model_flows)
        
        return model_exceedance, model_flows
    
    def compute_model_fdc_at_quantiles(self):
        """Compute model FDC interpolated at quantile evaluation points."""

        model_exceedance, model_flows = self._compute_model_fdc_base()

        # Interpolate at quantile evaluation points
        model_fdc = np.interp(
            self.quantile_points,
            model_exceedance[::-1],  # Reverse: high to low exceedance
            model_flows[::-1]        # Reverse: high to low flows
        )
        
        return model_fdc
    
    
    def create_residual_lines(self):
        """Create simple residual lines with safe updaters."""
        
        # PMF residual lines - no updaters, will be animated explicitly
        pmf_lines = VGroup()
        for i in range(len(self.observed_pmf)):
            y0, y1 = self.pmf_plot.bin_y_edges[i], self.pmf_plot.bin_y_edges[i + 1]
            y_pos = np.sqrt(y0 * y1)
            
            obs_pt = self.pmf_plot.axes.coords_to_point(self.observed_pmf[i] * 100, y_pos)
            model_pt = self.pmf_plot.axes.coords_to_point(self.model_probabilities[i] * 100, y_pos)
            
            line = Line(obs_pt, model_pt, color=COLORS["warning"], stroke_width=2)
            pmf_lines.add(line)
        
        # FDC residual lines - no updaters, will be animated explicitly
        fdc_lines = VGroup()
        initial_model_fdc = self.compute_model_fdc_at_quantiles()
        
        for i, q_val in enumerate(self.quantile_points):
            obs_pt = self.fdc_plot.axes.coords_to_point(q_val, self.observed_fdc[i])
            model_pt = self.fdc_plot.axes.coords_to_point(q_val, initial_model_fdc[i])
            
            line = Line(obs_pt, model_pt, color=COLORS["warning"], stroke_width=2)
            fdc_lines.add(line)
        
        self.pmf_residual_lines = pmf_lines
        self.fdc_residual_lines = fdc_lines
        
        # Show lines
        return [Create(pmf_lines), Create(fdc_lines)]
    
    
    def _update_pmf_residual_line_safe(self, line, idx, y_pos, obs_pt):
        """Safely update PMF residual line with validation."""
        try:
            # Validate model_probabilities exists and has correct shape
            if (hasattr(self, 'model_probabilities') and 
                self.model_probabilities is not None and
                len(self.model_probabilities) > idx):
                
                model_pt = self.pmf_plot.axes.coords_to_point(
                    float(self.model_probabilities[idx]) * 100, y_pos)
                
                # Validate the point coordinates
                if hasattr(model_pt, '__len__') and len(model_pt) >= 2:
                    line.put_start_and_end_on(obs_pt, model_pt)
        except (IndexError, TypeError, ValueError):
            pass  # Silently skip update if data is invalid
    
    def _update_fdc_residual_line_safe(self, line, idx, q_val, obs_pt):
        """Safely update FDC residual line with validation."""
        try:
            # Validate model_probabilities exists
            if (hasattr(self, 'model_probabilities') and 
                self.model_probabilities is not None):
                
                model_fdc = self.compute_model_fdc_at_quantiles()
                
                # Validate the FDC data and index
                if (model_fdc is not None and 
                    hasattr(model_fdc, '__len__') and 
                    len(model_fdc) > idx):
                    
                    model_pt = self.fdc_plot.axes.coords_to_point(q_val, float(model_fdc[idx]))
                    
                    # Validate the point coordinates
                    if hasattr(model_pt, '__len__') and len(model_pt) >= 2:
                        line.put_start_and_end_on(obs_pt, model_pt)
        except (IndexError, TypeError, ValueError):
            pass  # Silently skip update if data is invalid
    
    
    def demonstrate_model_updates(self):
        """Demonstrate how metrics change with different model approximations."""
        
        # Add transition text
        transition_text = Text(
            "How do metrics behave under different models?",
            font_size=26,
            color=COLORS["accent"]
        ).next_to(self.pmf_plot.axes, DOWN, buff=1.25)
        
        self.play(Write(transition_text))
        self.wait(1)
        
        # Calculate and show current model metrics vs observed
        # current_metrics = self.compute_performance_metrics(self.model_probabilities)
        
        self.play(FadeOut(transition_text))
        
        bimodal_probs = [0.1, 0.25, 0.05, 0.05, 0.1, 0.25, 0.15, 0.05]
        normed_bimodal = np.array(bimodal_probs) / np.sum(bimodal_probs)

        # worse
        uneven_offsets = np.array([0.8, 0.05, 0.05, 0.0125, 0.0125, 0.025, 0.05, 0.025])
        worse = np.array(self.observed_pmf) * 0.5 + uneven_offsets
        worse += np.abs(np.min(worse)) + 0.01  # Ensure no negatives
        worse /= np.sum(worse)
    
        better = np.array(self.observed_pmf) + uneven_offsets * 0.5
        better += np.abs(np.min(better)) + 0.01  # Ensure no negatives
        better /= np.sum(better)
        
        # Test different model approximations
        test_models = [
            # Worse approximation - more different from observed            
            (worse, "Poor Approximation"),  # More perturbed
            # Better approximation - closer to observed            
            (better, "Improved Approximation"),  # Slightly perturbed
            # Very different distribution
            (normed_bimodal, "Bimodal Distribution"),  # Bimodal
            (np.array(self.observed_pmf), "Perfect Match"),  # Exact match to observed
        ]

        for i, (model_probs, name) in enumerate(test_models):
            # Show model name
            model_label = Text(f"Model {i+1}: {name}", font_size=32, color=COLORS["accent"])
            model_label.move_to(transition_text, DOWN)
            
            if i > 0:
                self.play(Transform(prev_label, model_label))
            else:
                self.play(Write(model_label))
                prev_label = model_label
            
            # Set model probabilities as instance state (single source of truth)
            self.model_probabilities = model_probs
            
            # Update visualization and metrics using instance state
            self.update_model_visualization()
            self.animate_metric_update()
            
            self.wait(2)
        
        # Clean up
        # self.play(FadeOut(explanation_title), FadeOut(explanations), FadeOut(prev_label))
        
        
    def update_model_visualization(self):
        """Update the visual representation of the model with smooth animations using instance state."""
        
        # Collect all animations to play simultaneously
        animations = []
        
        # Model curve animations
        pmf_animation = self.animate_pmf_model_line()
        fdc_animation = self.animate_fdc_model_line()
        animations.extend([pmf_animation, fdc_animation])
        
        # Residual line animations (if they exist)
        if hasattr(self, 'pmf_residual_lines') and hasattr(self, 'fdc_residual_lines'):
            residual_animations = self.animate_residual_lines()
            animations.extend(residual_animations)
        
        # Play everything simultaneously
        if animations:
            self.play(*animations, run_time=1.2)
            

    def animate_pmf_model_line(self):
        """Create animation for PMF model line using instance state."""
        new_pmf_points = []
        print('Animating PMF model line with probabilities:', self.model_probabilities)
        for i, prob in enumerate(self.model_probabilities):
            y0 = self.pmf_plot.bin_y_edges[i]
            y1 = self.pmf_plot.bin_y_edges[i + 1]
            y_center = np.sqrt(y0 * y1)
            
            right_point = self.pmf_plot.axes.coords_to_point(prob * 100, y_center)
            new_pmf_points.append(right_point)
        
        return self.pmf_model_line.animate.set_points_smoothly(new_pmf_points)
    

    def animate_fdc_model_line(self):
        """Create animation for FDC model line using instance state - identical to PMF approach."""
        exceedance_probs, fdc_flows = self._compute_model_fdc_base()
        
        new_fdc_points = []
        for x, y in zip(exceedance_probs, fdc_flows):
            point = self.fdc_plot.axes.coords_to_point(x, y)
            new_fdc_points.append(point)
        
        return self.fdc_model_line.animate.set_points_smoothly(new_fdc_points)
    
    def animate_residual_lines(self):
        """Create animations for residual lines to sync with model curve changes."""
        animations = []
        
        # PMF residual line animations
        for i, line in enumerate(self.pmf_residual_lines):
            y0, y1 = self.pmf_plot.bin_y_edges[i], self.pmf_plot.bin_y_edges[i + 1]
            y_pos = np.sqrt(y0 * y1)
            
            obs_pt = self.pmf_plot.axes.coords_to_point(self.observed_pmf[i] * 100, y_pos)
            new_model_pt = self.pmf_plot.axes.coords_to_point(self.model_probabilities[i] * 100, y_pos)
            
            # Animate line to new endpoints
            animations.append(line.animate.put_start_and_end_on(obs_pt, new_model_pt))
        
        # FDC residual line animations
        model_fdc = self.compute_model_fdc_at_quantiles()
        for i, line in enumerate(self.fdc_residual_lines):
            q_val = self.quantile_points[i]
            
            obs_pt = self.fdc_plot.axes.coords_to_point(q_val, self.observed_fdc[i])
            new_model_pt = self.fdc_plot.axes.coords_to_point(q_val, model_fdc[i])
            
            # Animate line to new endpoints
            animations.append(line.animate.put_start_and_end_on(obs_pt, new_model_pt))
        
        return animations


    def animate_metric_update(self):
        """Animate the update of metric values using current model state."""
        
        nae, rmse, nse, kld = self.compute_performance_metrics()
        
        # Prepare all animations - tracker changes will automatically update display values
        tracker_animations = []
        color_animations = []
        
        metric_values = {"NAE": nae, "RMSE": rmse, "NSE": nse, "KLD": kld}
        
        for metric_name, new_val in metric_values.items():
            metric_info = self.metrics[metric_name]
            
            # Animate tracker value (DecimalNumber updates automatically via updater)  
            tracker_animations.append(metric_info["tracker"].animate.set_value(new_val))
            
            # Set color based on performance threshold
            is_good = metric_info["threshold"](new_val)
            color = COLORS["success"] if is_good else COLORS["warning"]
            color_animations.append(metric_info["display"].animate.set_color(color))
        
        # Play animations: values and colors change together
        self.play(*tracker_animations, *color_animations)
        


# For standalone testing
if __name__ == "__main__":
    scene = ModelEvaluationScene()
    scene.render()