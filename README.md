# FDC Amination: Flow Duration Curve Visualization

An educational animation series exploring Flow Duration Curves (FDCs) and their estimation methods in hydrology, built with Manim.

## Project Overview

This repository contains animated visualizations explaining:

1. **Flow Duration Curves**: What they are and how they're constructed
2. **Ungauged Basin Estimation**: Methods for predicting FDCs without direct measurements
3. **Performance Metrics**: How different evaluation metrics affect conclusions
4. **Applications**: Real-world uses in water resources engineering

## Project Structure

```
fdc_amination/
├── main.py                    # Main rendering controller
├── assets.py                  # Shared components and utilities
├── scenes/                    # Individual scene files
│   ├── scene1_introduction.py
│   ├── scene2_ungauged_estimation.py
│   ├── scene3_performance_metrics.py
│   └── scene4_conclusion.py
├── assets/                    # Data and resources
│   ├── data/                  # Streamflow datasets
│   └── fonts/                 # Custom fonts
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## Quick Start

1. **Install dependencies:**
   ```bash
   sudo apt-get update
   sudo apt-get install libcairo2-dev libpango1.0-dev
   pip install -r requirements.txt
   ```

2. **Render a single scene:**
   ```bash
   python main.py --scene intro --quality medium
   ```

3. **Render all scenes:**
   ```bash
   python main.py --scene all --quality high
   ```

4. **List available scenes:**
   ```bash
   python main.py --list-scenes
   ```

## Rendering Options

- **Quality levels:**
  - `low`: Quick tests (`-pql`)
  - `medium`: Preview quality (`-pqh`) 
  - `high`: Final quality (`-p -qk`)

- **Example commands:**
  ```bash
  # Quick preview of introduction scene
  python main.py --scene intro --quality low
  
  # High-quality render of performance metrics scene
  python main.py --scene metrics --quality high
  
  # Custom manim arguments
  python main.py --scene intro --extra-args "--write_to_movie" "--media_dir ./output"
  ```

## Scene Details

### Scene 1: Introduction to FDCs
- Defines Flow Duration Curves
- Shows construction from time series data  
- Explains exceedance probabilities
- **Key classes:** `IntroductionToFDC`, `FDCConstruction`

### Scene 2: Ungauged Basin Estimation  
- Presents the ungauged basin problem
- Demonstrates regionalization methods
- Shows remote sensing approaches
- Discusses uncertainty quantification
- **Key classes:** `UngaugedBasinEstimation`, `RegionalizationMethods`

### Scene 3: Performance Evaluation Metrics
- Compares NSE, RMSE, Percent Bias
- Shows how metrics can disagree
- Provides selection guidelines
- **Key classes:** `PerformanceEvaluationMetrics`, `MetricSensitivityAnalysis`

### Scene 4: Conclusion
- Summarizes key concepts
- Emphasizes "the metric is the message"
- Points to future research directions
- **Key classes:** `Conclusion`

## Data and Assets

The `assets.py` module provides:

- **StreamflowData**: Container for flow data with FDC computation methods
- **FDCPlot**: Reusable FDC visualization component  
- **TimeSeries**: Time series plot component
- **PerformanceMetrics**: Statistical evaluation functions
- **Color palette**: Consistent styling across scenes

### Sample data generation:
```python
from assets import load_sample_streamflow
data = load_sample_streamflow(n_years=10)
exceedance_probs, fdc_flows = data.compute_fdc()
```

## Technical Specifications

- **Manim version**: Community v0.19.0
- **Python**: 3.12+ recommended
- **Output**: 1920×1080, 30 fps, MP4 format
- **LaTeX packages**: amsmath, amssymb, physics
- **Fonts**: CMU Serif (primary), CMU Typewriter (monospace)

## Development Workflow

1. **Scene development:** Work in individual scene files under `scenes/`
2. **Testing:** Use `python main.py --scene <name> --quality low` for quick iterations
3. **Asset updates:** Modify `assets.py` for shared components
4. **Final render:** Use high quality for final outputs

## Performance Notes

- Use low quality (`-pql`) for rapid iteration during development
- Scene rendering time scales with complexity and quality settings
- Large datasets may need subsampling for smooth animations
- Consider using background processes for long renders

## Dependencies

Core requirements:
- **manim**: Animation framework
- **numpy/pandas**: Data processing  
- **matplotlib**: Additional plotting support
- **scipy**: Scientific computing

Optional for extended functionality:
- **requests**: USGS data API access
- **geopandas/rasterio**: Geospatial data processing
- **scikit-learn**: Machine learning methods

## Contributing

This project follows educational animation best practices:

1. Keep scenes focused on single concepts
2. Use consistent visual styling from `assets.py`
3. Include clear mathematical explanations
4. Test renders at multiple quality levels
5. Document scene learning objectives

## License

Educational content under CC-BY 4.0. Source code under MIT License.

## Acknowledgments

- Functional requirements based on hydrotechnical engineering education standards
- Sample data generation inspired by typical streamflow characteristics
- Performance metrics follow standard hydrology practices