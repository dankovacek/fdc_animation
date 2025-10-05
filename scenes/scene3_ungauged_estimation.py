"""
Scene 2: Estimating FDCs in Ungauged Basins

This scene explores methods for estimating Flow Duration Curves when no direct 
streamflow measurements are available (ungauged basins).

Learning objectives:
- Understand the ungauged basin problem
- Explore regionalization approaches
- Demonstrate remote sensing methods
- Show uncertainty in estimates
"""

from manim import *
import numpy as np
import sys
from pathlib import Path

# Add parent directory to path to import assets
sys.path.append(str(Path(__file__).parent.parent))
from assets import (
    MonitoringStation, load_monitoring_station,
    StreamflowData, FDCPlot, COLORS, create_title_slide, 
    load_sample_streamflow, PerformanceMetrics
)

class UngaugedBasinEstimation(Scene):
    """Main scene for ungauged basin FDC estimation methods."""
    
    def construct(self):
        # Title
        self.show_title()
        self.wait(2)
        
        # Problem statement
        self.present_ungauged_problem()
        self.wait(2)
        
        # Regionalization method
        self.demonstrate_regionalization()
        self.wait(2)
        
        # Remote sensing approach
        self.show_remote_sensing_method()
        self.wait(2)
        
        # Uncertainty analysis
        self.discuss_uncertainty()
        self.wait(2)
    
    def show_title(self):
        """Display scene title."""
        title = create_title_slide(
            "FDC Estimation in Ungauged Basins",
            "Methods for predicting streamflow when no data exists"
        )
        self.play(Write(title))
        self.wait(1)
        self.play(FadeOut(title))
    
    def present_ungauged_problem(self):
        """Explain the challenge of ungauged basins."""
        # Problem statement
        problem_title = Text("The Ungauged Basin Problem", font_size=32, color=COLORS["primary"])
        
        challenge_text = VGroup(
            Text("Challenge:", font_size=24, color=COLORS["accent"]),
            Text("• 80% of global watersheds lack streamflow data", font_size=20),
            Text("• Water management decisions still needed", font_size=20),
            Text("• Design floods, water supply, environmental flows", font_size=20),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        
        solution_text = VGroup(
            Text("Solution Approaches:", font_size=24, color=COLORS["accent"]),
            Text("• Regionalization (transfer from similar basins)", font_size=20),
            Text("• Remote sensing and satellite data", font_size=20),
            Text("• Hydrological modeling", font_size=20),
            Text("• Machine learning methods", font_size=20),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        
        # Arrange content
        content = VGroup(problem_title, challenge_text, solution_text)
        content.arrange(DOWN, buff=0.8)
        
        self.play(Write(problem_title))
        self.wait(1)
        self.play(Write(challenge_text))
        self.wait(1)
        self.play(Write(solution_text))
        self.wait(2)
        self.play(FadeOut(content))
    
    def demonstrate_regionalization(self):
        """Show regionalization method with donor basins."""
        # Title
        title = Text("Regionalization Method", font_size=28, color=COLORS["primary"])
        title.to_edge(UP)
        
        # Create reference (donor) FDCs
        donor1 = load_sample_streamflow(n_years=10)
        donor2_flows = donor1.flows * 1.5 + np.random.normal(0, 5, len(donor1.flows))
        donor2 = StreamflowData(donor2_flows, donor1.dates)
        
        donor3_flows = donor1.flows * 0.7 + np.random.normal(0, 3, len(donor1.flows))
        donor3 = StreamflowData(donor3_flows, donor1.dates)
        
        # Create FDC plots for donors
        fdc1 = FDCPlot(donor1, width=4, height=2.5)
        fdc2 = FDCPlot(donor2, width=4, height=2.5)
        fdc3 = FDCPlot(donor3, width=4, height=2.5)
        
        # Position donor FDCs
        fdc1.shift(LEFT * 4 + UP * 1)
        fdc2.shift(UP * 1)
        fdc3.shift(RIGHT * 4 + UP * 1)
        
        # Labels for donor basins
        label1 = Text("Donor Basin 1", font_size=16, color=COLORS["primary"])
        label2 = Text("Donor Basin 2", font_size=16, color=COLORS["primary"])
        label3 = Text("Donor Basin 3", font_size=16, color=COLORS["primary"])
        
        label1.next_to(fdc1, DOWN, buff=0.1)
        label2.next_to(fdc2, DOWN, buff=0.1)
        label3.next_to(fdc3, DOWN, buff=0.1)
        
        self.play(Write(title))
        self.play(
            Create(fdc1), Create(fdc2), Create(fdc3),
            Write(label1), Write(label2), Write(label3)
        )
        self.wait(1)
        
        # Show regionalization process
        process_text = Text("Step: Weight and combine based on basin similarity", 
                          font_size=20, color=COLORS["neutral"])
        process_text.next_to(title, DOWN, buff=0.3)
        self.play(Write(process_text))
        
        # Create estimated FDC (weighted average)
        weights = [0.4, 0.35, 0.25]  # Example weights
        
        # Compute weighted average FDC
        exc_probs, flows1 = donor1.compute_fdc()
        _, flows2 = donor2.compute_fdc()
        _, flows3 = donor3.compute_fdc()
        
        estimated_flows = (weights[0] * flows1 + weights[1] * flows2 + weights[2] * flows3)
        estimated_data = StreamflowData(estimated_flows[:len(donor1.flows)])  # Approximate
        
        estimated_fdc = FDCPlot(estimated_data, width=6, height=3)
        estimated_fdc.shift(DOWN * 2)
        estimated_fdc.curve.set_color(COLORS["accent"])
        
        estimated_label = Text("Estimated FDC (Ungauged Basin)", 
                             font_size=20, color=COLORS["accent"])
        estimated_label.next_to(estimated_fdc, DOWN, buff=0.2)
        
        # Animate creation of estimate
        self.play(
            Create(estimated_fdc),
            Write(estimated_label)
        )
        
        # Show weights
        weight_text = Text(f"Weights: {weights[0]:.1f}, {weights[1]:.1f}, {weights[2]:.1f}", 
                         font_size=18, color=COLORS["neutral"])
        weight_text.next_to(estimated_label, DOWN, buff=0.2)
        self.play(Write(weight_text))
        
        self.wait(2)
        self.play(FadeOut(VGroup(
            title, process_text, fdc1, fdc2, fdc3, 
            label1, label2, label3, estimated_fdc, estimated_label, weight_text
        )))
    
    def show_remote_sensing_method(self):
        """Demonstrate remote sensing approach."""
        title = Text("Remote Sensing Approach", font_size=28, color=COLORS["primary"])
        title.to_edge(UP)
        
        # Create conceptual diagram
        inputs_title = Text("Satellite Inputs:", font_size=24, color=COLORS["accent"])
        inputs = VGroup(
            Text("• Precipitation (GPM, TRMM)", font_size=18),
            Text("• Evapotranspiration (MODIS)", font_size=18),
            Text("• Land cover (Landsat)", font_size=18),
            Text("• Topography (SRTM)", font_size=18),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        
        inputs_box = VGroup(inputs_title, inputs).arrange(DOWN, buff=0.3)
        inputs_box.shift(LEFT * 4)
        
        # Model box
        model_box = Rectangle(width=3, height=2, color=COLORS["primary"])
        model_text = VGroup(
            Text("Hydrological", font_size=16),
            Text("Model", font_size=16),
            Text("or", font_size=14),
            Text("ML Algorithm", font_size=16)
        ).arrange(DOWN, buff=0.1)
        model_text.move_to(model_box.get_center())
        
        # Output
        output_title = Text("Output:", font_size=24, color=COLORS["success"])
        output_fdc = Text("Estimated FDC", font_size=18, color=COLORS["success"])
        output_box = VGroup(output_title, output_fdc).arrange(DOWN, buff=0.3)
        output_box.shift(RIGHT * 4)
        
        # Arrows
        arrow1 = Arrow(inputs_box.get_right(), model_box.get_left(), color=COLORS["neutral"])
        arrow2 = Arrow(model_box.get_right(), output_box.get_left(), color=COLORS["neutral"])
        
        self.play(Write(title))
        self.play(Write(inputs_box))
        self.wait(0.5)
        self.play(Create(arrow1))
        self.play(Create(model_box), Write(model_text))
        self.wait(0.5)
        self.play(Create(arrow2))
        self.play(Write(output_box))
        self.wait(1)
        
        # Add advantages/challenges
        advantages = VGroup(
            Text("Advantages:", font_size=20, color=COLORS["success"]),
            Text("• Global coverage", font_size=16),
            Text("• Consistent methodology", font_size=16),
            Text("• Real-time updates possible", font_size=16),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        advantages.shift(DOWN * 2 + LEFT * 2)
        
        challenges = VGroup(
            Text("Challenges:", font_size=20, color=COLORS["warning"]),
            Text("• Lower accuracy than gauged sites", font_size=16),
            Text("• Model uncertainty", font_size=16),
            Text("• Validation difficulties", font_size=16),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        challenges.shift(DOWN * 2 + RIGHT * 2)
        
        self.play(Write(advantages), Write(challenges))
        self.wait(2)
        
        self.play(FadeOut(VGroup(
            title, inputs_box, model_box, model_text, output_box,
            arrow1, arrow2, advantages, challenges
        )))
    
    def discuss_uncertainty(self):
        """Show uncertainty in ungauged basin estimates."""
        title = Text("Uncertainty in Estimates", font_size=28, color=COLORS["primary"])
        title.to_edge(UP)
        
        # Create true vs estimated FDCs with uncertainty bands
        true_data = load_sample_streamflow(n_years=10)
        
        # Create multiple estimates to show uncertainty
        estimates = []
        for i in range(5):
            noise = np.random.normal(1, 0.2, len(true_data.flows))
            est_flows = true_data.flows * noise
            estimates.append(StreamflowData(est_flows, true_data.dates))
        
        # Plot true FDC
        true_fdc = FDCPlot(true_data, width=8, height=4)
        true_fdc.curve.set_color(COLORS["success"])
        true_fdc.shift(DOWN * 0.5)
        
        # Plot estimated FDCs with transparency
        est_curves = VGroup()
        for est_data in estimates:
            est_fdc = FDCPlot(est_data, width=8, height=4)
            est_fdc.curve.set_color(COLORS["accent"]).set_opacity(0.4)
            est_fdc.shift(DOWN * 0.5)
            # Only add the curve, not the axes (to avoid overlap)
            est_curves.add(est_fdc.curve)
        
        # Labels
        true_label = Text("True FDC (if gauged)", font_size=18, color=COLORS["success"])
        est_label = Text("Estimated FDCs (uncertainty)", font_size=18, color=COLORS["accent"])
        
        legend = VGroup(true_label, est_label).arrange(DOWN, buff=0.2)
        legend.next_to(true_fdc, RIGHT, buff=0.5)
        
        self.play(Write(title))
        self.play(Create(true_fdc))
        self.play(Write(true_label.copy().next_to(true_fdc, DOWN, buff=0.2)))
        self.wait(1)
        
        self.play(Create(est_curves))
        self.play(Write(est_label.copy().next_to(true_fdc, DOWN, buff=0.5)))
        self.wait(1)
        
        # Add uncertainty quantification
        uncertainty_text = VGroup(
            Text("Uncertainty Quantification:", font_size=20, color=COLORS["primary"]),
            Text("• Confidence intervals", font_size=16),
            Text("• Ensemble methods", font_size=16),
            Text("• Validation against gauged basins", font_size=16),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        uncertainty_text.next_to(true_fdc, RIGHT, buff=1)
        
        self.play(Write(uncertainty_text))
        self.wait(2)
        
        self.play(FadeOut(VGroup(
            title, true_fdc, est_curves, uncertainty_text
        )))

class RegionalizationMethods(Scene):
    """Detailed scene on different regionalization approaches."""
    
    def construct(self):
        # This could show:
        # - Regression-based methods
        # - Index-flood method  
        # - Machine learning approaches
        # - Basin similarity measures
        pass