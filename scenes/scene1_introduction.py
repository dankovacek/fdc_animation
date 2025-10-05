"""
Scene 1: Introduction to Flow Duration Curves

This scene introduces the concept of Flow Duration Curves (FDCs) and demonstrates
how they are constructed from streamflow data.

Learning objectives:
- Define what a Flow Duration Curve is
- Show the relationship between time series and FDCs  
- Demonstrate the statistical interpretation of exceedance probabilities
"""


from manim import (UP, DOWN, LEFT, RIGHT, VGroup, Text, MathTex, Create, Write, ORIGIN, 
FadeOut, DashedLine, Arrow, Scene, Transform, ReplacementTransform, DecimalNumber,
Tex, Axes, LogBase, VMobject, Dot)
import numpy as np
import sys
from pathlib import Path

# Add parent directory to path to import assets
sys.path.append(str(Path(__file__).parent.parent))
from assets import (
    PMFPlot, FDCPlot, TimeSeries, MonitoringStation, 
    COLORS, create_title_slide, load_monitoring_station, load_sample_streamflow
)

class IntroductionToFDC(Scene):
    """Main scene class for FDC introduction."""
    
    def construct(self):
        # Development mode - set to True for faster iteration
        # Title slide
        self.show_title()
        self.wait(1)
        
        # What is a Flow Duration Curve?
        self.define_fdc()
        self.wait(1.0 )
        # Build PMF from time series data
        self.build_pmf_from_timeseries()
        self.wait(1.5)
        # Show PMF updating
        self.pmf_plot.animate_pmf_updating(timeseries=self.timeseries, scene=self)
        
        # Transform PMF to FDC
        self.transform_pmf_to_fdc()

        self.wait(2)
        # clear the scene
        self.play(
            FadeOut(self.timeseries), 
            FadeOut(self.pmf_plot), 
            FadeOut(self.fdc_plot), 
            FadeOut(self.fdc_title), 
            FadeOut(self.fdc_curve),
            )        
        self.wait(1)
    
    def show_title(self):
        """Display the scene title."""
        title = create_title_slide(
            "Introduction to the\nFlow Duration Curve",
            "Understanding water availability"
        )
        
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
    
    def define_fdc(self):
        """Define what an FDC is conceptually."""
        # Definition text
        definition = VGroup(
            Text("Flow Duration Curve (FDC)", font_size=36, color=COLORS["primary"]),
            Text("A cumulative frequency curve that shows the percentage", font_size=24),
            Text("of time that flow in a stream is likely to equal or exceed", font_size=24),
            Text("a given value.", font_size=24),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        
        # Key uses box
        uses_title = Text("Applications:", font_size=32, color=COLORS["accent"])
        uses_list = VGroup(
            Text("• Water supply planning", font_size=24),
            Text("• Hydropower design", font_size=24),
            Text("• Environmental flow assessment", font_size=24),
            Text("• Flood and drought analysis", font_size=24),
            Text("• Hydrological model calibration", font_size=24),
        ).arrange(DOWN, aligned_edge=LEFT)
        
        uses_box = VGroup(uses_title, uses_list).arrange(DOWN)
        
        # Animate in
        self.play(Write(definition))
        self.wait(1)
        # shift the definition up a bit
        self.play(definition.animate.shift(UP * 2))
        uses_box.next_to(definition, DOWN, buff=0.25)
        self.play(Write(uses_box))
        self.wait(2)
        self.play(FadeOut(definition), FadeOut(uses_box))

    def build_pmf_from_timeseries(self):
        """Show how PMF is built from time series data."""
        # Load monitoring station (new approach)
        self.station = load_monitoring_station('08MH147')
        
        # Display station information
        station_info = Text(
            f"Station: {self.station.name}  ({self.station.station_id})\n"
            f"Drainage Area:  {self.station.drainage_area:.1f} km²" if self.station.drainage_area else "",
            font_size=26,
            color=COLORS["accent"],
            # add line spacing
            line_spacing=1.2
        )
        station_info.to_edge(DOWN)

        # Add text explanation
        explanation = Text(
            "Step 1: Observe streamflow", 
            font_size=32, 
            color=COLORS["neutral"]
        )
        explanation.to_edge(UP)

        # Create time series plot using the station
        self.timeseries = TimeSeries(self.station, width=5, height=3.5)
        
        # Show time series
        self.play(Write(explanation))
        self.wait(1)
        self.play(Create(self.timeseries), Write(station_info))
        self.wait(1)
        
        # Reset stream to ensure clean start for visible step-by-step animation
        self.timeseries.reset_stream(scene=self, animate=False)  # No animation needed since it should be empty
        self.wait(0.5)
        self.timeseries.animate_step_by_step(self, num_points=50, delay=0.05)
        self.wait(0.5)
        
        # Add transformation explanation
        transform_text = Text(
            "Step 2: Normalize to unit area, log transform, and quantize", 
            font_size=26, 
            color=COLORS["neutral"]
        )
        transform_text.to_edge(UP)

        self.play(
            # FadeOut(ts_title)
            FadeOut(explanation), FadeOut(station_info)
        )
        self.wait(0.5)
        self.play(Write(transform_text))
        self.timeseries.transform_to_unit_area_and_log_scale(scene=self, animate=True)
        # Animation: move timeseries up and bring in FDC
        self.play(
            self.timeseries.animate.shift(LEFT * 2.75),
        )
        w, h = self.timeseries.width, self.timeseries.height
        self.pmf_plot = PMFPlot(self.station, timeseries=self.timeseries, width=w, height=h)

        self.play(
            Create(self.pmf_plot),
        )
        self.wait(1)

        # add log-space quantile "hbars"
        self.pmf_plot.add_logspace_bin_lines(scene=self, animate=True)

        self.play(FadeOut(transform_text))
        

    def transform_pmf_to_fdc(self):
        """Transform PMF → CDF (by stacking) → FDC (via 1-F(x)) with visual connections."""
        # Title for the transformation
        transform_title = Text(
            "Step 3: PMF → CDF → FDC Transformation", 
            font_size=26, 
            color=COLORS["primary"]
        )
        transform_title.to_edge(UP)
        self.play(Write(transform_title))
        
        # Get current PMF state (bin counts and probabilities)
        bin_counts = self.pmf_plot.bin_counts.copy()
        total_obs = self.pmf_plot.total_observations
        bin_probabilities = [count / total_obs for count in bin_counts]
        
        # Step 1: Create CDF by stacking PMF bars (cumulative sum from bottom up)
        cumulative_text = Text("Stack PMF → Cumulative Distribution (CDF=F(x))", font_size=20, color=COLORS["accent"])
        cumulative_text.next_to(self.pmf_plot, UP, buff=0.2)
        self.play(Write(cumulative_text), FadeOut(self.pmf_plot.probability_labels))
        
        # Compute cumulative probabilities (from low flow to high flow)
        cumulative_probs = []
        cumsum = 0
        for i, prob in enumerate(bin_probabilities):
            cumsum += prob
            print(i, prob, cumsum, self.pmf_plot.probability_labels[i].number)
            cumulative_probs.append(cumsum)

        assert np.isclose(cumsum, 1.0, atol=0.002), "Cumulative probabilities do not sum to 1."
        
        # Convert to percentages for visualization
        cumulative_pcts = [prob * 100 for prob in cumulative_probs]
        self.pmf_plot.probability_labels.set_opacity(0)

        # Create CDF bars by modifying copies of PMF bars to show stacking
        self.cdf_bars, stack = VGroup(), VGroup()        
        for i, (pmf_bar, cum_pct) in enumerate(zip(self.pmf_plot.bars, cumulative_pcts)):
            
            # Get bin y-coordinates
            y0 = self.pmf_plot.bin_y_edges[i]
            y1 = self.pmf_plot.bin_y_edges[i + 1]
            
            # Create CDF bar extending from 0 to cumulative percentage
            cdf_bar = VMobject(
                ).set_fill(opacity=0).set_points_as_corners([
                self.pmf_plot.axes.coords_to_point(0, y0),
                self.pmf_plot.axes.coords_to_point(cum_pct, y0),
                self.pmf_plot.axes.coords_to_point(cum_pct, y1),
                self.pmf_plot.axes.coords_to_point(0, y1),
                self.pmf_plot.axes.coords_to_point(0, y0)
            ]).set_stroke(opacity=0).set_fill(opacity=0, color=COLORS['accent'])
            
            stack.add(pmf_bar.copy())
            if i < len(self.pmf_plot.bars) - 1:
                next_bar = self.pmf_plot.bars[i+1]
                # remove the cdf_bar outline
                self.play(cdf_bar.animate.set_fill(opacity=0.5), run_time=0.1)
                self.play(
                    stack.set_fill(opacity=0.5, color=COLORS['accent']).animate.next_to(next_bar, RIGHT, buff=0.),
                    )
                self.wait(0.1)

            self.cdf_bars.add(cdf_bar)

        self.play(self.cdf_bars.animate.set_fill(opacity=0.5), FadeOut(stack), FadeOut(cumulative_text))
        self.pmf_plot.add(self.cdf_bars)
        self.wait(1.5)

        # scale the two plots to fit better horizontally
        screen_width = 14
        w = screen_width / self.timeseries.axes.x_length
        self.play(
            self.timeseries.animate.scale(0.26 * w, about_point=self.timeseries.get_left()).to_edge(LEFT).shift(UP * 0.5),
        )
        self.play(
            self.pmf_plot.animate.scale(0.26 * w, about_point=self.pmf_plot.get_left()).next_to(self.timeseries, RIGHT, buff=0.2)
            )
        
        # Step 2: Transform CDF to FDC via exceedance probability        
        # Compute exceedance probabilities
        exceedance_probs = [1 - cum_prob for cum_prob in cumulative_probs]
        exceedance_pcts = [prob * 100 for prob in exceedance_probs]
        
        # Get bin y-centers for FDC plotting
        bin_y_centers = []
        for i in range(len(self.pmf_plot.bin_y_edges) - 1):
            y0, y1 = self.pmf_plot.bin_y_edges[i], self.pmf_plot.bin_y_edges[i + 1]
            bin_y_centers.append(np.sqrt(y0 * y1))  # Geometric mean for log scale
        
        # Create FDC plot using the new FDCPlot class
        self.fdc_plot = FDCPlot(
            data_source=self.station,  # Use the station from earlier
            timeseries=self.timeseries,
            width=self.pmf_plot.axes.x_length,
            height=self.pmf_plot.axes.y_length,
        )
                
        self.fdc_plot.scale(0.26 * w).next_to(self.pmf_plot, RIGHT, buff=0.25)
        
        exceedance_text = Text("CDF → FDC via Exceedance = 1 - F(x)", font_size=20, color=COLORS["accent"])
        exceedance_text.next_to(self.fdc_plot, UP, buff=0.1)
        self.play(Write(exceedance_text))
        
        # Animate FDC plot creation
        self.play(Create(self.fdc_plot))
        self.wait(0.5)
        
        # Add the FDC series derived from PMF bins
        self.fdc_plot.add_pmf_derived_fdc(
            self.pmf_plot,
            name="pmf_derived",
            color=COLORS["water"],
            animate=True,
            scene=self
        )
        
        # Create connecting arrows from CDF to FDC points
        connecting_arrows = VGroup()
        
        for i, (cdf_bar, y_center, exc_pct) in enumerate(zip(self.cdf_bars, bin_y_centers, exceedance_pcts)):
            # Get FDC point location
            fdc_point = self.fdc_plot.axes.coords_to_point(exc_pct, y_center)
            
            # Start point at right edge of CDF bar
            cdf_right = cdf_bar.get_right()
            
            # Create arrow showing transformation
            arrow = Arrow(
                cdf_right, fdc_point,
                color=COLORS["accent"], stroke_width=3,
            )
            connecting_arrows.add(arrow)
        
        # Animate arrows
        self.play(Create(connecting_arrows))
        self.wait(1)
        
        # Get the FDC data to create a curve
        fdc_x_data, fdc_y_data = self.fdc_plot.get_series_data("pmf_derived")
        
        # Create FDC curve through the points
        fdc_curve = None
        if len(fdc_x_data) > 1:
            # Convert data back to screen coordinates
            fdc_points = []
            for x, y in zip(fdc_x_data, fdc_y_data):
                point = self.fdc_plot.axes.coords_to_point(x, y)
                fdc_points.append(point)
                
            fdc_curve = VMobject(color=COLORS["water"], stroke_width=3)
            fdc_curve.set_points_smoothly(fdc_points)
            self.fdc_plot.add(fdc_curve)
            self.play(Create(fdc_curve))
        self.wait(1.5)
        
        # Clean up intermediate elements
        self.play(
            FadeOut(transform_title),
            FadeOut(exceedance_text),
            FadeOut(connecting_arrows),
            FadeOut(self.cdf_bars)
        )
        # remove the cdf bars from the pmf plot
        self.pmf_plot.remove(self.cdf_bars)
        
        # Add final FDC label
        fdc_title = Text("Flow Duration Curve", font_size=24, color=COLORS["primary"])
        fdc_title.next_to(self.fdc_plot, UP, buff=0.2)
        self.play(Write(fdc_title))
        self.wait(2)
        
        # Store FDC components for later use (updated to use FDCPlot)
        self.fdc_curve = fdc_curve
        self.fdc_title = fdc_title

        
    def explain_exceedance_probabilities(self):
        """Explain the statistical interpretation of exceedance probabilities."""
        # Create a simple FDC for explanation
        
        title = Text("Exceedance Probability Interpretation", font_size=32, color=COLORS["neutral"])
        title.to_edge(UP, buff=0.25)
        
        self.play(Write(title))
        self.wait(1)
        
        # # Scale the timeseries group so that each it is 1/3 the width of the screen, keep aspect
        # screen_width = 14  # Manim default scene width
        # timeseries_width = self.timeseries.axes.x_length
        # self.play(
        #     self.timeseries.animate.scale(0.27 * screen_width / timeseries_width, about_point=self.timeseries.get_left()).to_edge(LEFT).shift(UP *  1)
        #     )
        # self.play(
        #     self.pmf_plot.animate.scale(0.27 * screen_width / timeseries_width, about_point=self.pmf_plot.get_left()).next_to(self.timeseries, RIGHT, buff=0.2)
        # )
        # self.wait(2)

        # Add an FDC based on the current state of the PMF


    def scene_conclusion(self):
        """Conclude the scene with key takeaways."""
        conclusion_title = Text("Key Takeaways", font_size=36, color=COLORS["primary"])
        
        takeaways = VGroup(
            Text("✓ FDCs summarize streamflow variability", font_size=24, color=COLORS["success"]),
            Text("✓ X-axis: Exceedance probability (%)", font_size=24, color=COLORS["success"]),
            Text("✓ Y-axis: Flow magnitude", font_size=24, color=COLORS["success"]),
            Text("✓ Essential tool for water resources engineering", font_size=24, color=COLORS["success"]),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.4)
        
        conclusion = VGroup(conclusion_title, takeaways).arrange(DOWN, buff=0.8)
        
        self.play(Write(conclusion))
        self.wait(3)
        self.play(FadeOut(conclusion))
