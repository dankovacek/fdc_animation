"""
Scene 4: Conclusion

Recap key points and provide final thoughts on FDC estimation.

Learning objectives:
- Summarize main concepts from previous scenes
- Emphasize the importance of method selection
- Encourage further exploration
"""

from manim import *
import numpy as np
import sys
from pathlib import Path

# Add parent directory to path to import assets
sys.path.append(str(Path(__file__).parent.parent))
from assets import COLORS, create_title_slide, MonitoringStation, load_monitoring_station

class Conclusion(Scene):
    """Final scene wrapping up the FDC animation series."""
    
    def construct(self):
        # Title
        self.show_title()
        self.wait(2)
        
        # Recap key concepts
        self.recap_concepts()
        self.wait(2)
        
        # Key takeaways
        self.key_takeaways()
        self.wait(2)
        
        # Future directions
        self.future_directions()
        self.wait(2)
        
        # Final message
        self.final_message()
        self.wait(3)
    
    def show_title(self):
        """Display scene title."""
        title = create_title_slide(
            "Conclusion",
            "The metric is the message"
        )
        self.play(Write(title))
        self.wait(1)
        self.play(FadeOut(title))
    
    def recap_concepts(self):
        """Recap the main concepts covered."""
        title = Text("What We've Learned", font_size=32, color=COLORS["primary"])
        title.to_edge(UP)
        
        concepts = VGroup(
            Text("1. Flow Duration Curves (FDCs)", font_size=24, color=COLORS["accent"]),
            Text("   • Statistical summary of streamflow variability", font_size=18),
            Text("   • Essential tool for water resources planning", font_size=18),
            Text(""),
            Text("2. Ungauged Basin Estimation", font_size=24, color=COLORS["accent"]),
            Text("   • Regionalization from similar basins", font_size=18),
            Text("   • Remote sensing and satellite data", font_size=18),
            Text("   • Important to quantify uncertainty", font_size=18),
            Text(""),
            Text("3. Performance Evaluation", font_size=24, color=COLORS["accent"]),
            Text("   • Different metrics emphasize different aspects", font_size=18),
            Text("   • No single metric tells the complete story", font_size=18),
            Text("   • Choose metrics based on application needs", font_size=18),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        
        concepts.next_to(title, DOWN, buff=0.5)
        
        self.play(Write(title))
        
        # Animate concepts one by one
        for i, concept in enumerate(concepts):
            if concept.text:  # Skip empty lines
                self.play(Write(concept), run_time=0.5)
                if i in [3, 7]:  # Pause after each main section
                    self.wait(1)
        
        self.wait(2)
        self.play(FadeOut(VGroup(title, concepts)))
    
    def key_takeaways(self):
        """Present the most important takeaways."""
        title = Text("Key Takeaways", font_size=32, color=COLORS["primary"])
        title.to_edge(UP)
        
        takeaway_title = Text("The Metric is the Message", font_size=28, color=COLORS["accent"])
        takeaway_title.next_to(title, DOWN, buff=0.8)
        
        takeaways = VGroup(
            Text("✓ FDCs provide crucial insights into streamflow behavior", font_size=20, color=COLORS["success"]),
            Text("✓ Ungauged basin methods enable global water assessment", font_size=20, color=COLORS["success"]),
            Text("✓ Metric choice significantly affects evaluation conclusions", font_size=20, color=COLORS["success"]),
            Text("✓ Consider your application when selecting methods and metrics", font_size=20, color=COLORS["success"]),
            Text("✓ Uncertainty quantification is essential for decision-making", font_size=20, color=COLORS["success"]),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.4)
        
        takeaways.next_to(takeaway_title, DOWN, buff=0.8)
        
        self.play(Write(title))
        self.wait(0.5)
        self.play(Write(takeaway_title))
        self.wait(0.5)
        
        for takeaway in takeaways:
            self.play(Write(takeaway), run_time=0.8)
            self.wait(0.3)
        
        self.wait(2)
        self.play(FadeOut(VGroup(title, takeaway_title, takeaways)))
    
    def future_directions(self):
        """Discuss future research directions."""
        title = Text("Future Research Directions", font_size=28, color=COLORS["primary"])
        title.to_edge(UP)
        
        directions = VGroup(
            Text("Emerging Opportunities:", font_size=24, color=COLORS["accent"]),
            Text(""),
            Text("• Machine learning for regionalization", font_size=18),
            Text("• Integration of multiple satellite data sources", font_size=18),
            Text("• Real-time FDC updating", font_size=18),
            Text("• Climate change impact assessment", font_size=18),
            Text("• Improved uncertainty quantification methods", font_size=18),
            Text(""),
            Text("Applications:", font_size=24, color=COLORS["accent"]),
            Text(""),
            Text("• Water availability assessment", font_size=18),
            Text("• Ecosystem service valuation", font_size=18),
            Text("• Hydropower potential mapping", font_size=18),
            Text("• Flood risk in ungauged areas", font_size=18),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        
        directions.next_to(title, DOWN, buff=0.5)
        
        self.play(Write(title))
        
        # Animate in groups
        emerging = VGroup(*directions[:7])
        applications = VGroup(*directions[8:])
        
        self.play(Write(emerging))
        self.wait(1)
        self.play(Write(applications))
        self.wait(2)
        
        self.play(FadeOut(VGroup(title, directions)))
    
    def final_message(self):
        """Final inspirational message."""
        # Quote-style message
        quote = VGroup(
            Text('"Understanding water is understanding life"', 
                 font_size=32, color=COLORS["primary"], style=ITALIC),
            Text(""),
            Text("Flow Duration Curves help us quantify and predict", font_size=20),
            Text("one of our most precious resources", font_size=20),
            Text(""),
            Text("The tools and metrics we choose", font_size=20, color=COLORS["accent"]),
            Text("shape the decisions we make", font_size=20, color=COLORS["accent"]),
        ).arrange(DOWN, buff=0.3)
        
        # Add decorative elements
        box = Rectangle(
            width=quote.width + 1,
            height=quote.height + 1,
            color=COLORS["primary"],
            stroke_width=2
        ).move_to(quote.get_center())
        
        final_group = VGroup(box, quote)
        
        self.play(Create(box))
        self.play(Write(quote))
        self.wait(2)
        
        # Add call to action
        cta = VGroup(
            Text("Continue exploring:", font_size=20, color=COLORS["neutral"]),
            Text("• Apply these methods to your local watersheds", font_size=16),
            Text("• Experiment with different metrics", font_size=16),
            Text("• Consider uncertainty in your analyses", font_size=16),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        
        cta.next_to(final_group, DOWN, buff=1)
        
        self.play(Write(cta))
        self.wait(3)
        
        # Fade everything out
        self.play(FadeOut(VGroup(final_group, cta)))
        
        # End credit
        credit = Text("Thank you for learning about Flow Duration Curves!", 
                     font_size=24, color=COLORS["primary"])
        self.play(Write(credit))
        self.wait(2)
        self.play(FadeOut(credit))